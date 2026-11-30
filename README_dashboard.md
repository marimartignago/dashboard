# Dashboard live de NPS

Aplicação Streamlit que consulta o endpoint `/nps` ao iniciar a sessão e quando a pessoa solicita atualização. O painel permite filtrar período e `userRole`, alternar a evolução entre mês e trimestre, e consultar o NPS por perfil.

## Publicação desta entrega

- **Dashboard público:** https://asksuite-nps-dashboard.streamlit.app/
- **Repositório público:** https://github.com/marimartignago/dashboard
- Hospedagem: Streamlit Community Cloud.
- O painel é público, conforme solicitado; qualquer pessoa com o link pode visualizar os dados apresentados. A senha da API fica nos secrets do serviço e não está no repositório.

## Rodar localmente

1. Use Python 3.10 ou superior e instale as dependências:

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Configure a senha da API no ambiente, sem incluí-la no código ou no repositório:

   ```bash
   export REVOPS_API_PASSWORD='sua-senha-da-api'
   ```

   Opcionalmente, defina `REVOPS_API_USER` (padrão `candidato`) e `REVOPS_API_BASE_URL` (padrão: host do desafio).

3. Inicie o painel:

   ```bash
   streamlit run nps_dashboard.py
   ```

## Publicar gratuitamente no Streamlit Community Cloud

O Community Cloud oferece hospedagem gratuita e permite que o app seja privado. Para publicar:

1. Coloque `nps_dashboard.py` e `requirements.txt` na raiz de um repositório GitHub dedicado. O repositório pode ser privado.
2. Entre em [share.streamlit.io](https://share.streamlit.io/) com GitHub e autorize o acesso ao repositório.
3. Crie o app apontando para o repositório, a branch e `nps_dashboard.py`.
4. Em **Advanced settings → Secrets**, configure os valores abaixo. Não use nem compartilhe a senha em texto no código:

   ```toml
   REVOPS_API_PASSWORD = "<senha da API>"
   REVOPS_API_USER = "candidato"
   REVOPS_API_BASE_URL = "https://teste-revopsseuusuarioworkersdev.hanielle-azevedo.workers.dev"
   ```

5. Mantenha o app privado e convide a equipe avaliadora como viewers. O Streamlit envia convites por e-mail; cada pessoa precisa aceitar o convite para abrir o painel.

O Community Cloud atualmente permite um app privado gratuito por workspace. Apps implantados de repositórios privados são privados por padrão; o acesso pode ser concedido individualmente pelo painel do Streamlit.

## Regras de cálculo e qualidade

- NPS = percentual de promotores (notas 9–10) menos percentual de detratores (0–6); notas 7–8 são neutras.
- Cópias exatas com o mesmo `response_id` são deduplicadas. IDs repetidos com conteúdo conflitante interrompem a atualização.
- Respostas sem `response_id` são mantidas individualmente e aparecem no resumo de qualidade.
- Notas inválidas ou ausentes e datas não interpretáveis não entram no cálculo; as contagens ficam visíveis no painel.
- O horário de resposta é interpretado em UTC.

## Publicação para a equipe

O código lê segredos do ambiente local ou do cofre `st.secrets` do Community Cloud; a senha fica no servidor, fora do navegador. O app local não implementa login próprio; não exponha uma instância pública sem uma camada de autenticação.

Depois de publicar, abra o endereço pela conta da equipe, confirme o carregamento e o botão de atualização, e inclua o link com acesso de visualização liberado para a avaliação.
