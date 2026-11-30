# Asksuite RevOps Dashboard

Painel com duas visões para o desafio técnico.

- Abrir painel: https://asksuite-nps-dashboard.streamlit.app/
- NPS live: consulta /nps ao iniciar a sessão ou ao clicar em Atualizar dados agora.
- Forecast: pipeline bruto, ponderado e elegível por etapa, time e mês, além do cenário ajustado por saúde.
- Referência do forecast: 30/10/2026; usa snapshots exportados pelo notebook.
- Acesso público, conforme definido para a entrega.
- Streamlit Community Cloud: apps sem tráfego por 12 horas podem entrar em repouso e ser reativados na visita.

Veja README_dashboard.md para detalhes. A senha da API fica nos secrets do Streamlit Community Cloud; nunca a inclua no repositório.
