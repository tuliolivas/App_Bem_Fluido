# Bem Fluído — Aplicação Web (Banco de Dados 1 · UFC)

Aplicação web desenvolvida em **Python + Flask + psycopg 3 + PostgreSQL** para gestão de clientes, produtos, fornecedores, depósitos, estoque, pedidos e relatórios analíticos do banco `Bem_Fluido` (esquema `bem_fluido`).

## 1. Requisitos

- **Python** 3.14 ou superior
- **PostgreSQL** 14 ou superior (suporte a procedures com parâmetros `OUT`)
- Dependências Python (instaladas via `requirements.txt`): `flask` e `psycopg[binary]`

## 2. Estrutura do Projeto

```text
App_Bem_Fluido/
├── app.py                 # Ponto de entrada Flask, middlewares e tratamento de erros HTTP
├── config.py              # Configurações de conexão e segurança de cookies
├── db.py                  # Camada de acesso ao PostgreSQL (consultar, executar, chamar_procedure)
├── auth.py                # Login via banco, sessão em memória, papel, CSRF e decoradores
├── erros.py               # Tradução de exceções do PostgreSQL para mensagens amigáveis
├── restaurar_banco.py     # Automação para criar o banco e executar os scripts SQL em ordem
├── rotas/                 # Blueprints por módulo (painel, clientes, produtos, fornecedores, depositos, pedidos, relatorios, integridade)
├── templates/             # Páginas HTML com Jinja2 + Bootstrap local
├── static/                # Bootstrap e Chart.js locais (execução 100% offline)
├── scripts_sql/           # Scripts 01 a 06c das etapas do banco de dados
└── requirements.txt       # Dependências mínimas
```

## 3. Preparação do Banco de Dados

O nome do banco é **`Bem_Fluido`** (com maiúsculas). A cadeia de scripts SQL deve ser executada na seguinte ordem:

```text
06b → 01 → 02 → 03 → 04 → 05 → 06a → 06c
```

Você pode executar todos automaticamente pelo terminal (com o ambiente virtual ativo):

```bash
python restaurar_banco.py
```

## 4. Instalação e Execução da Aplicação

### Windows (PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### Linux e macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Acesse **`http://127.0.0.1:5000`** no navegador.

### Variáveis de Ambiente Opcionais
Caso o PostgreSQL esteja em outra porta ou host, defina:
- `BF_DB_HOST` (padrão: `localhost`)
- `BF_DB_PORT` (padrão: `5432`)
- `BF_DB_NAME` (padrão: `Bem_Fluido`)
- `BF_SECRET_KEY` (chave secreta da sessão Flask)

## 5. Usuários de Teste

A autenticação conecta diretamente ao PostgreSQL com o usuário informado e identifica seu grupo (`gerente` ou `estagiario`):

| Usuário | Senha | Perfil | Permissões |
| :--- | :--- | :--- | :--- |
| `mariana` | `123` | **Gerente** | Leitura completa, cadastros, fluxo de pedidos, cancelamentos e remoções |
| `pedro` | `321` | **Estagiário** | Somente leitura (listagens, detalhes, relatórios, painel e integridade) |

## 6. Funcionalidades Implementadas

- **Autenticação e Segurança:** Sessão armazenada em memória no servidor com expiração de 30 minutos por inatividade, proteção CSRF em todos os formulários `POST` e dupla camada de permissão (rotas Flask + privilégios no PostgreSQL).
- **Painel Gerencial:** Indicadores gerais, gráficos locais com Chart.js (Consultas C1 e C6) e alerta de estoque crítico (Consulta C8).
- **Cadastros e Regras de Negócio:** Clientes PF/PJ via procedures (`cadastrar_cliente_pf` / `cadastrar_cliente_pj`), produtos com preço inicial em transação única, validação de custo < preço vigente e histórico imutável de estoque.
- **Fluxo de Pedidos:** Criação via `criar_pedido`, inclusão de itens via `adicionar_item_pedido`, pagamentos via `registrar_pagamento`, avanço controlado de status (`PENDENTE → SEPARACAO → ENVIADO → ENTREGUE`) e cancelamento com estorno automático via `cancelar_pedido`.
- **Relatórios e Integridade:** Execução das consultas C1 a C8 com exportação para CSV e tela de verificação de integridade (`2a` a `2g` do script 04).
