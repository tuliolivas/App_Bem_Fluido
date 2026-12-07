## Arquitetura e Destaques Técnicos

O sistema foi projetado sem ORMs para explorar diretamente os recursos avançados do **PostgreSQL** (views analíticas, stored procedures com parâmetros `OUT`, gatilhos de integridade e controle de privilégios por *roles*), mantendo a aplicação web desacoplada em camadas.

### Fluxo da Arquitetura em Camadas

```mermaid
flowchart LR
    A[Navegador<br/>HTML + Bootstrap + Chart.js] -->|HTTP / CSRF Token| B[Flask<br/>auth.py + Blueprints]
    B -->|SQL Parametrizado| C[Camada de Dados<br/>db.py + erros.py]
    C -->|psycopg 3<br/>Credenciais da Sessão| D[(PostgreSQL<br/>Banco Bem_Fluido)]
```

### Principais Decisões de Engenharia

- **Segurança e Controle de Acesso em Dupla Camada:**
  - A autenticação valida as credenciais conectando diretamente ao PostgreSQL e identifica o papel (`gerente` ou `estagiario`) via `pg_has_role`.
  - Além dos decoradores nas rotas Flask (`@login_obrigatorio`, `@gerente_obrigatorio`), o próprio banco impõe privilégios reais (`GRANT`/`REVOKE`), bloqueando operações não autorizadas mesmo em requisições forçadas.
  - Sessões armazenadas em memória no servidor (*server-side*) com identificador aleatório (`secrets.token_urlsafe`), expiração por inatividade (30 min), proteção contra fixação de sessão e validação de token **CSRF** em todas as requisições `POST`.

- **Regras de Negócio Centralizadas no Banco:**
  - **Stored Procedures (`CALL`):** Operações críticas como cadastro de clientes (`cadastrar_cliente_pf` / `_pj`), abertura de pedidos (`criar_pedido`), inclusão de itens (`adicionar_item_pedido`), registro de pagamentos (`registrar_pagamento`) e cancelamentos com estorno automático (`cancelar_pedido`) são executadas de forma atômica no banco.
  - **Gatilhos (*Triggers*):** Garantem exclusividade entre Pessoa Física e Jurídica, recálculo automático do `valor_total` dos pedidos e máquina de estados do fluxo logístico (`PENDENTE → SEPARACAO → ENVIADO → ENTREGUE`).

- **Tratamento de Exceções Independente de Idioma:**
  - O módulo `erros.py` intercepta exceções do driver `psycopg.errors` diretamente pela classe (`InsufficientPrivilege`, `UniqueViolation`, `ForeignKeyViolation`, `CheckViolation`, `RaiseException`), traduzindo restrições do banco em mensagens amigáveis sem expor SQL ou detalhes internos.

- **Operação 100% Offline e Reprodutível:**
  - Assets locais (Bootstrap 5 e Chart.js) para funcionamento sem dependência de CDN.
  - Script `restaurar_banco.py` multiplataforma (Windows, Linux e macOS) que cria o banco e executa toda a cadeia de scripts SQL (`06b` a `06c`) automaticamente.