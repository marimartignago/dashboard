"""Live NPS dashboard for the RevOps technical challenge."""

from __future__ import annotations

import os
from datetime import date

import pandas as pd
import requests
import streamlit as st


DEFAULT_API_URL = "https://teste-revopsseuusuarioworkersdev.hanielle-azevedo.workers.dev"
REQUIRED_COLUMNS = {"response_id", "account_id", "score", "userRole", "date"}

st.set_page_config(
    page_title="NPS | Asksuite RevOps",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


def setting(name: str, default: str | None = None) -> str | None:
    """Read a setting from the environment or Streamlit's secret store."""
    value = os.getenv(name)
    if value:
        return value
    try:
        value = st.secrets.get(name)
    except Exception:
        value = None
    return value or default


API_BASE_URL = (setting("REVOPS_API_BASE_URL", DEFAULT_API_URL) or DEFAULT_API_URL).rstrip("/")
API_USER = setting("REVOPS_API_USER", "candidato") or "candidato"
st.markdown(
    """
    <style>
      .block-container {padding-top: 2rem; padding-bottom: 2.5rem; max-width: 1440px;}
      [data-testid="stMetric"] {background: #f5f8fc; border: 1px solid #e6edf5;
        padding: 1rem 1.1rem; border-radius: 12px;}
      .small-note {color: #667085; font-size: .9rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


def fetch_nps() -> dict:
    """Fetch the live NPS payload; credentials stay on the server."""
    password = setting("REVOPS_API_PASSWORD")
    if not password:
        raise RuntimeError("A variável REVOPS_API_PASSWORD não está configurada no servidor.")
    try:
        response = requests.get(
            f"{API_BASE_URL}/nps",
            auth=(API_USER, password),
            headers={"Accept": "application/json"},
            timeout=(10, 60),
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        raise RuntimeError("A API demorou para responder. Tente atualizar novamente.") from exc
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "desconhecido"
        raise RuntimeError(f"A API retornou HTTP {status}. Verifique o acesso e tente novamente.") from exc
    except requests.RequestException as exc:
        raise RuntimeError("Não foi possível conectar à API. Tente novamente mais tarde.") from exc
    except ValueError as exc:
        raise RuntimeError("A API não retornou um JSON válido.") from exc

    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise RuntimeError("Formato inesperado da resposta da API; esperava uma lista em 'data'.")
    return payload


def normalize_responses(payload: dict) -> tuple[pd.DataFrame, dict]:
    """Validate schema, deduplicate identified responses and classify NPS."""
    raw = pd.DataFrame(payload["data"])
    missing_columns = REQUIRED_COLUMNS.difference(raw.columns)
    if missing_columns:
        raise RuntimeError("Colunas ausentes na API: " + ", ".join(sorted(missing_columns)))

    rows_received = len(raw)
    raw["_response_key"] = raw["response_id"].astype("string").str.strip()
    raw.loc[raw["response_id"].isna() | raw["_response_key"].eq(""), "_response_key"] = pd.NA

    identified = raw.loc[raw["_response_key"].notna()].copy()
    missing_id = raw.loc[raw["_response_key"].isna()].copy()
    duplicate_rows = identified.loc[identified["_response_key"].duplicated(keep=False)]
    comparison_columns = [column for column in raw.columns if column not in {"response_id", "_response_key"}]
    conflicting_keys = [
        response_key
        for response_key, group in duplicate_rows.groupby("_response_key", sort=False, dropna=False)
        if len(group[comparison_columns].drop_duplicates()) > 1
    ]
    if conflicting_keys:
        raise RuntimeError(
            f"Foram encontrados {len(conflicting_keys)} response_id repetidos com conteúdo conflitante. "
            "A atualização foi interrompida para evitar descarte silencioso."
        )

    deduplicated = identified.drop_duplicates(subset="_response_key", keep="first")
    df = pd.concat([deduplicated, missing_id], ignore_index=True)
    duplicate_rows_removed = rows_received - len(df)

    df["score_numeric"] = pd.to_numeric(df["score"], errors="coerce")
    df["score_valid"] = (
        df["score_numeric"].between(0, 10)
        & df["score_numeric"].mod(1).eq(0)
    )
    df["classification"] = pd.Series(pd.NA, index=df.index, dtype="string")
    df.loc[df["score_valid"] & df["score_numeric"].le(6), "classification"] = "Detrator"
    df.loc[df["score_valid"] & df["score_numeric"].between(7, 8), "classification"] = "Neutro"
    df.loc[df["score_valid"] & df["score_numeric"].between(9, 10), "classification"] = "Promotor"
    df["nps_points"] = df["classification"].map(
        {"Detrator": -100, "Neutro": 0, "Promotor": 100}
    )

    df["user_role"] = df["userRole"].astype("string").str.strip().str.upper()
    df.loc[df["user_role"].eq(""), "user_role"] = pd.NA
    df["user_role"] = df["user_role"].fillna("SEM PERFIL")
    df["date_utc"] = df["date"].apply(parse_timestamp)
    df["date_clean"] = df["date_utc"].dt.tz_localize(None)
    df["month"] = df["date_clean"].dt.strftime("%Y-%m")
    df["quarter"] = (
        df["date_clean"].dt.year.astype("Int64").astype("string")
        + "-Q"
        + df["date_clean"].dt.quarter.astype("Int64").astype("string")
    )

    valid = df.loc[df["nps_points"].notna() & df["date_clean"].notna()].copy()
    quality = {
        "rows_received": rows_received,
        "rows_after_deduplication": len(df),
        "duplicate_rows_removed": duplicate_rows_removed,
        "missing_response_id": int(df["_response_key"].isna().sum()),
        "invalid_or_missing_score": int(df["nps_points"].isna().sum()),
        "unparsed_date": int(df["date_clean"].isna().sum()),
        "valid_responses": len(valid),
    }
    return df, quality


def parse_timestamp(value):
    if pd.isna(value) or not str(value).strip():
        return pd.NaT
    try:
        return pd.to_datetime(value, errors="coerce", utc=True)
    except (ValueError, TypeError, OverflowError):
        return pd.NaT


def summarize(frame: pd.DataFrame, group_column: str) -> pd.DataFrame:
    result = (
        frame.groupby(group_column, dropna=False)
        .agg(
            respostas=("nps_points", "count"),
            promotores=("classification", lambda values: values.eq("Promotor").sum()),
            neutros=("classification", lambda values: values.eq("Neutro").sum()),
            detratores=("classification", lambda values: values.eq("Detrator").sum()),
            nps=("nps_points", "mean"),
        )
        .reset_index()
    )
    result["nps"] = result["nps"].round(2)
    return result


st.title("NPS | Customer Success")
st.caption("Leitura live do endpoint `/nps` · atualizado na abertura da sessão ou ao solicitar atualização")

if st.button("↻ Atualizar dados agora", type="primary") or "nps_payload" not in st.session_state:
    try:
        with st.spinner("Buscando respostas atualizadas…"):
            st.session_state["nps_payload"] = fetch_nps()
            st.session_state["nps_fetched_at"] = pd.Timestamp.now(tz="UTC")
    except RuntimeError as exc:
        st.error(str(exc))
        st.stop()

try:
    df, quality = normalize_responses(st.session_state["nps_payload"])
except RuntimeError as exc:
    st.error(str(exc))
    st.stop()

valid = df.loc[df["nps_points"].notna() & df["date_clean"].notna()].copy()
if valid.empty:
    st.warning("Não há respostas válidas com data interpretável para exibir.")
    st.stop()

with st.sidebar:
    st.header("Filtros")
    min_date = valid["date_clean"].min().date()
    max_date = valid["date_clean"].max().date()
    selected_dates = st.date_input(
        "Período",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    roles = sorted(valid["user_role"].dropna().unique().tolist())
    selected_roles = st.multiselect("Perfil de usuário", roles, default=roles)
    granularity_label = st.radio("Agrupar evolução por", ["Mês", "Trimestre"], horizontal=True)

if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
elif isinstance(selected_dates, date):
    start_date = end_date = selected_dates
else:
    start_date, end_date = min_date, max_date

filtered = valid.loc[
    valid["date_clean"].dt.date.between(start_date, end_date)
    & valid["user_role"].isin(selected_roles)
].copy()

st.markdown(
    "**Fórmula:** NPS = % de promotores (notas 9–10) − % de detratores (0–6). "
    "Notas 7–8 são neutras."
)

if filtered.empty:
    st.warning("Nenhuma resposta válida corresponde aos filtros selecionados.")
else:
    promoters = int(filtered["classification"].eq("Promotor").sum())
    neutrals = int(filtered["classification"].eq("Neutro").sum())
    detractors = int(filtered["classification"].eq("Detrator").sum())
    response_count = len(filtered)
    nps = 100 * (promoters - detractors) / response_count

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("NPS", f"{nps:.2f}")
    k2.metric("Respostas válidas", f"{response_count:,}")
    k3.metric("Promotores", f"{promoters:,}")
    k4.metric("Detratores", f"{detractors:,}")

    period_column = "month" if granularity_label == "Mês" else "quarter"
    period_title = "mensal" if granularity_label == "Mês" else "trimestral"
    by_period = summarize(filtered, period_column).sort_values(period_column)
    by_role = summarize(filtered, "user_role").sort_values("nps")

    col_trend, col_roles = st.columns([1.5, 1])
    with col_trend:
        st.subheader(f"Evolução {period_title}")
        st.line_chart(by_period.set_index(period_column)["nps"])
        st.dataframe(by_period, use_container_width=True, hide_index=True)
    with col_roles:
        st.subheader("NPS por perfil")
        st.bar_chart(by_role.set_index("user_role")["nps"])
        st.dataframe(by_role, use_container_width=True, hide_index=True)

with st.expander("Qualidade e tratamento das respostas"):
    st.markdown(
        "- Cópias exatas com o mesmo `response_id` são deduplicadas; IDs repetidos com conteúdo conflitante "
        "interrompem a atualização.\n"
        "- Respostas sem `response_id` são mantidas individualmente e contabilizadas.\n"
        "- Notas ausentes, não numéricas, fracionárias ou fora de 0–10 e datas não interpretáveis não entram no NPS."
    )
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Registros recebidos", f"{quality['rows_received']:,}")
    q2.metric("Cópias excedentes removidas", f"{quality['duplicate_rows_removed']:,}")
    q3.metric("Notas inválidas/ausentes", f"{quality['invalid_or_missing_score']:,}")
    q4.metric("Datas não interpretadas", f"{quality['unparsed_date']:,}")
    if quality["missing_response_id"]:
        st.info(f"Respostas sem response_id mantidas sem deduplicação: {quality['missing_response_id']:,}.")

fetched_at = st.session_state["nps_fetched_at"].strftime("%d/%m/%Y %H:%M UTC")
st.divider()
st.caption(f"Fonte: `/nps` · Última atualização da API: {fetched_at} · Respostas válidas no conjunto: {quality['valid_responses']:,}")
