# ⚽ ArenaERP — Complexo Desportivo (Futebol Society + Bar/Loja)

Sistema Integrado de Gestão (**ERP Transacional Integrado** — 1ª VA) desenvolvido em **Python**, **Streamlit**, **SQLAlchemy 2.0** e **PostgreSQL (Supabase)**.

---

## 1. Arquitetura do Projeto

```text
complexo-desportivo-erp/
├── .streamlit/
│   ├── config.toml                # Tema visual e configuracoes do servidor Streamlit
│   └── secrets.toml.example       # Modelo de credenciais (Supabase + Google OAuth)
├── database/
│   ├── connection.py              # Engine SQLAlchemy (@st.cache_resource) e transacoes atomicas
│   └── schema.sql                 # DDL completo e idempotente para PostgreSQL (15 tabelas + indices)
├── repositories/                  # Camada de acesso puro a dados (SQL parametrizado)
├── services/                      # Regras de negocio e transacoes atomicas entre modulos
├── ui/
│   ├── components.py              # Helpers de formatacao R$, badges e tratamento de erros
│   └── pages/                     # 6 modulos multipagina (01_cadastros a 06_financeiro)
├── app.py                         # Entry point, autenticacao Google (st.login) e st.navigation
└── requirements.txt               # Dependencias Python
```

---

## 2. Configuração do Banco de Dados (Supabase)

1. Acesse [supabase.com](https://supabase.com) e crie um novo projeto (região recomendada: **South America / São Paulo**).
2. No menu lateral do projeto, abra **SQL Editor** → **New Query**.
3. Copie todo o conteúdo do arquivo [`database/schema.sql`](database/schema.sql), cole no editor e clique em **Run**.
   - Verifique em **Table Editor** se as **15 tabelas** foram criadas corretamente.
4. Para obter a string de conexão (`DATABASE_URL`):
   - No topo do painel do Supabase, clique em **Connect** (ou em **Project Settings → Database**).
   - Escolha a aba **Transaction pooler** (porta `6543`) ou **Session pooler** (porta `5432`) — *recomendado para compatibilidade IPv4 no Streamlit Cloud*.
   - Copie a URI no formato:
     ```text
     postgresql://postgres.[SEU_PROJECT_REF]:[SUA_SENHA]@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?sslmode=require
     ```
   - Substitua `[SUA_SENHA]` pela senha definida na criação do projeto (se tiver caracteres especiais como `@`, `#`, `?`, faça URL-encode).

---

## 3. Configuração do Login com Google (Google Cloud OAuth 2.0)

O sistema usa a autenticação nativa do Streamlit (`st.login("google")` + `Authlib`).

1. Acesse o [Google Cloud Console](https://console.cloud.google.com/).
2. Crie um projeto (ou selecione um existente).
3. Vá em **APIs e Serviços → Tela de permissão OAuth** (ou **Google Auth Platform → Branding / Audience**):
   - Escolha **Externo**, preencha o nome do app e seu e-mail.
   - Em **Usuários de teste**, adicione os e-mails Google que poderão testar enquanto o app estiver em modo de teste (ou publique o app).
4. Vá em **Credenciais → Criar credenciais → ID do cliente OAuth**:
   - Tipo de aplicativo: **Aplicativo da Web**.
   - Em **URIs de redirecionamento autorizados**, adicione:
     - Para rodar localmente: `http://localhost:8501/oauth2callback`
     - Para produção no Streamlit Cloud: `https://SEU-APP.streamlit.app/oauth2callback`
5. Copie o **Client ID** e o **Client Secret**.

---

## 4. Executando Localmente

```bash
cd complexo-desportivo-erp

# 1. Crie e ative o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate   # No Windows: .venv\Scripts\activate

# 2. Instale as dependencias
pip install -r requirements.txt

# 3. Configure os segredos locais
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Edite .streamlit/secrets.toml com sua DATABASE_URL e credenciais do Google OAuth

# 4. Inicie a aplicacao
streamlit run app.py
```

### Modo de Teste Local sem Google OAuth (`DEV_MODE`)
Apenas para testes locais rápidos (desativado por padrão em produção):
```bash
DEV_MODE=true streamlit run app.py
```

---

## 5. Deploy no Streamlit Community Cloud

1. Suba a pasta do projeto para um repositório no **GitHub** (verifique que `.streamlit/secrets.toml` **não** foi enviado — ele já está no `.gitignore`).
2. Acesse [share.streamlit.io](https://share.streamlit.io/) e clique em **Create app**.
3. Selecione o repositório, a branch (`main`) e informe o caminho do arquivo principal:
   - Se a raiz do repo for `complexo-desportivo-erp`: `app.py`
   - Se a pasta estiver dentro do repo: `complexo-desportivo-erp/app.py`
4. Clique em **Advanced settings → Secrets** e cole o conteúdo abaixo com seus dados reais (lembrando de atualizar a `redirect_uri` com a URL pública do seu app!):

```toml
DATABASE_URL = "postgresql://postgres.[SEU_PROJECT_REF]:[SUA_SENHA]@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?sslmode=require"

[auth]
redirect_uri = "https://SEU-APP.streamlit.app/oauth2callback"
cookie_secret = "SUA_CHAVE_SECRETA_ALEATORIA_COM_32_CARACTERES_OU_MAIS"

[auth.google]
client_id = "SEU_CLIENT_ID.apps.googleusercontent.com"
client_secret = "SEU_CLIENT_SECRET"
server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
```

5. Clique em **Deploy!** e valide se a URL `https://SEU-APP.streamlit.app/oauth2callback` está cadastrada exatamente igual no Google Cloud Console.
