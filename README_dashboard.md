# Dashboard de NPS e Forecast

Aplicação Streamlit com NPS live e visualização do forecast por etapa, time e mês. O NPS consulta /nps ao iniciar a sessão ou quando a pessoa solicita atualização. A visão de forecast usa snapshots do notebook, com referência em 30/10/2026.

## Links

- Dashboard público: https://asksuite-nps-dashboard.streamlit.app/
- Repositório público: https://github.com/marimartignago/dashboard
- Hospedagem: Streamlit Community Cloud.
- Acesso público, como pede o enunciado (links liberados para a equipe de avaliação); qualquer pessoa com o link pode ver as métricas agregadas, inclusive valores do forecast.
- Apps sem tráfego por 12 horas podem entrar em repouso. Uma visita permite reativá-los, com possível espera de inicialização.

## Rodar localmente

Use Python 3.10 ou superior:

~~~bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export REVOPS_API_PASSWORD='sua-senha-da-api'
streamlit run nps_dashboard.py
~~~

Opcionalmente, configure REVOPS_API_USER (padrão candidato) e REVOPS_API_BASE_URL (padrão: host do desafio). Não coloque a senha no código, no repositório ou no navegador.

A visão Forecast lê os CSVs em data/: forecast_por_etapa.csv, forecast_por_time.csv, forecast_por_mes.csv, forecast_ajustado_por_time.csv, forecast_upsell_exposicao_risco.csv e limiares_p25_uso_por_mercado.csv (opcional). Para regenerá-los, execute o notebook e copie esses arquivos de revops_output/ para data/. Versão atual: notebook reexecutado em 01/12/2026.

## Publicar no Streamlit Community Cloud

O app já está publicado. Para uma nova publicação, selecione o repositório, a branch e nps_dashboard.py em https://share.streamlit.io/. Configure REVOPS_API_PASSWORD, REVOPS_API_USER e REVOPS_API_BASE_URL em Advanced settings → Secrets.

## NPS e qualidade

- NPS = percentual de promotores (notas 9–10) menos percentual de detratores (0–6); notas 7–8 são neutras.
- Cópias exatas do mesmo response_id são deduplicadas. IDs repetidos com conteúdo conflitante interrompem a atualização.
- Respostas sem response_id são mantidas e contabilizadas individualmente.
- Notas inválidas ou ausentes e datas não interpretáveis não entram no cálculo; as contagens aparecem no painel.
- O timestamp de resposta é interpretado em UTC.

## Forecast

- Ponderado base: valor do deal aberto multiplicado pelo peso oficial da etapa.
- Elegível: ponderado após as decisões de qualidade e alocação temporal documentadas.
- Ajustado por saúde: cenário de sensibilidade aplicado somente a upsells elegíveis; não substitui o forecast comercial.
- Sinal de risco: conta churned, NPS por conta negativo ou atividades/ações de bot abaixo do P25 das contas ativas do mesmo mercado (BR 34,5/383,5; EMEA 37/301; LATAM 34/244,75).
- Fatores: churned 0%; com sinal 50%; dados incompletos 75%; sem sinal 100%; um fator por deal.
- Resultado atual: forecast elegível US$ 1.577.670; ajustado US$ 877.392,50 (−44,4%); 12 de 16 upsells elegíveis com sinal (97,7% do upsell elegível).
- Todos os valores são USD. Os CSVs são snapshot, não consulta live de /deals.
