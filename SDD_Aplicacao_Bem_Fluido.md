# SDD — Aplicação Web Bem Fluído

Documento de Projeto de Software · Banco de Dados 1 (UFC) · Versão 1.0 · 06/12/2026

## 1. Introdução

### 1.1 Objetivo

Descrever o projeto de uma aplicação web que realiza **consultas, inserções e remoções** nas relações do banco `Bem_Fluido`, criadas nas etapas 1 a 6c do trabalho. O documento cobre a estrutura de pastas, a arquitetura, as telas, as regras, a segurança, a execução e os testes.

### 1.2 Escopo

**Dentro do escopo:** login com os perfis do banco, listagens e relatórios baseados nas views e consultas existentes, cadastros, fluxo de pedido pelas procedures, remoções com mensagens claras, painel com gráficos e tela de integridade.

**Fora do escopo:** edição geral de registros (só o status do pedido), aprovação de pagamentos, cadastro de usuários do banco, implantação em servidor, internacionalização.

### 1.3 Rastreabilidade com o enunciado

| Exigência do enunciado | Como é atendida |
| --- | --- |
| Consultas, inserções e remoções nas relações | Seções 10 e 11 |
| Consultas baseadas em consultas, visões e procedimentos das etapas 1 a 6c | Seção 6 (mapa de reaproveitamento) |
| Extra: interface gráfica (+0,5) | Aplicação web |
| Extra: perfis de acesso (+0,5) | Login com `mariana` (gerente) e `pedro` (estagiário), permissões reais do banco |
| Extra: gráficos (+0,5) | Painel com Chart.js |
| Extra: tela de integridade (+0,5) | Verificações 2a a 2g do script 04 |
| Extra: fluxo de status do pedido (+0,5) | Só oferece transições aceitas pelo gatilho |
| Extras opcionais | Filtros nas listagens, exportação CSV |

Meta: no mínimo 3 extras (+1,5); o plano mira 5 para dar margem.

### 1.4 Glossário

- **Gerente / estagiário:** papéis do PostgreSQL criados no script 06b.
- **Procedure:** procedimento armazenado chamado com `CALL`.
- **Parâmetro OUT:** valor devolvido por uma procedure; ao chamar, passa-se `NULL` nessa posição.

## 2. Decisões de projeto

| Tema | Decisão | Motivo |
| --- | --- | --- |
| Linguagem | Python 3.14.3 | Já instalado; sugerido pelo enunciado |
| Framework web | Flask | Pequeno, simples de aprender |
| Driver | psycopg 3 (`psycopg[binary]`) | Há pacotes prontos para 3.14; exceções por tipo de erro do banco |
| Acesso a dados | SQL puro parametrizado, sem ORM | É uma disciplina de banco; reaproveita views e procedures |
| Interface | Jinja2 + Bootstrap local + Chart.js local | Funciona offline na apresentação |
| Autenticação | Conexão real ao banco com o usuário digitado | Usa os privilégios das etapas 6b e 6c |
| Dependências | Só `flask` e `psycopg[binary]` | Instalação mínima para o professor |
| Regras de negócio | No banco sempre que possível (procedures e gatilhos) | Uma única fonte de verdade |
| Pedido novo | Sempre pela procedure `criar_pedido` | Nunca nasce vazio nem fora de `PENDENTE` |

## 3. Arquitetura

```
Navegador  →  Flask (rotas)  →  camada de dados (db.py)  →  psycopg  →  PostgreSQL
   HTML           blueprints       consultar / executar /         Bem_Fluido
   Bootstrap      + templates      chamar_procedure               esquema bem_fluido
```

Camadas:

1. **Apresentação:** templates Jinja2 e arquivos estáticos.
2. **Rotas:** uma por módulo (clientes, produtos, fornecedores, depósitos, pedidos, relatórios, integridade). Validam a entrada, chamam a camada de dados e escolhem o template.
3. **Dados:** funções genéricas que abrem a conexão do usuário logado, executam SQL parametrizado e traduzem erros.
4. **Banco:** tabelas, views, consultas, procedures, gatilhos e privilégios.

Princípios: toda consulta usa parâmetros; toda operação com mais de um comando roda em uma única transação; o banco é a segunda linha de defesa das permissões.

## 4. Estrutura de pastas

```
bem_fluido_app/
├── app.py                 # cria o Flask, registra rotas, ponto de entrada
├── config.py              # host, porta, nome do banco, chave secreta
├── db.py                  # conexão, consultar, executar, chamar_procedure
├── auth.py                # login, logout, sessão, papel, CSRF, decoradores
├── erros.py               # tradução dos erros do banco para mensagens
├── rotas/
│   ├── painel.py
│   ├── clientes.py
│   ├── produtos.py        # inclui preços e vínculo com fornecedores
│   ├── fornecedores.py    # inclui contatos
│   ├── depositos.py       # inclui registros de estoque
│   ├── pedidos.py         # itens, pagamentos, status, cancelamento
│   ├── relatorios.py      # C1 a C8 e exportação CSV
│   └── integridade.py     # verificações do script 04
├── templates/
│   ├── base.html          # menu, avisos, rodapé
│   ├── login.html
│   ├── painel.html
│   └── (uma pasta por módulo com lista, formulário e detalhe)
├── static/
│   ├── css/               # bootstrap.min.css e estilo.css
│   └── js/                # bootstrap.bundle.min.js, chart.umd.min.js, app.js
├── scripts_sql/           # 01, 02, 03, 04, 05, 06a, 06b, 06c
├── requirements.txt       # flask e psycopg[binary]
└── README.md              # instalação, execução, usuários de teste
```

## 5. Banco de dados e scripts

### 5.1 Ordem de execução

**06b → 01 → 02 → 03 → 04 → 05 → 06a → 06c**

O 06b cria os papéis e pode ser repetido. O 01 apaga e recria o esquema, portanto os privilégios precisam ser reaplicados pelo 06c sempre que a cadeia for refeita. Depois de rodar, o script 04 deve retornar zero linhas em 2a a 2g.

### 5.2 Objetos usados

- **Tabelas (14):** clientes, telefones\_cliente, pessoas\_fisicas, pessoas\_juridicas, pedidos, transacoes\_financeiras, fornecedores, contatos\_fornecedor, produtos, historico\_precos, depositos, fornece, contem, armazena.
- **Views:** `vw_painel_pedidos`, `vw_lucro_itens`, `vw_lucro_pedidos`, `vw_estoque_atual`, `vw_preco_vigente`.
- **Procedures:** `adicionar_item_pedido`, `criar_pedido`, `registrar_pagamento`, `cancelar_pedido`, `cadastrar_cliente_pf`, `cadastrar_cliente_pj`.
- **Gatilhos:** exclusividade PF/PJ, total do pedido, transição de status.

### 5.3 Atenção ao nome do banco

O nome é `Bem_Fluido`, com maiúsculas. Na aplicação, usa-se exatamente esse texto, sem aspas. Em SQL, ele precisa de aspas duplas, como no `GRANT CONNECT` do 06c.

## 6. Mapa de reaproveitamento das etapas

| Objeto das etapas | Onde é usado |
| --- | --- |
| `vw_painel_pedidos` | Lista de pedidos, filtros e painel |
| `vw_lucro_itens` e `vw_lucro_pedidos` | Detalhe do pedido e relatório de lucro |
| `vw_estoque_atual` | Tela de estoque e detalhe do produto |
| `vw_preco_vigente` | Lista de produtos e validação de custo |
| Consulta C1 | Relatório de faturamento por tipo de cliente e pagamento; gráfico no painel |
| Consulta C2 | Relatório de clientes sem pagamento aprovado |
| Consulta C3 | Relatório de produtos com preço acima de todos os custos |
| Consulta C4 | Comparação de custos entre fornecedores |
| Consulta C5 | Produtos comprados por pessoas jurídicas |
| Consulta C6 | Margem por categoria; gráfico no painel |
| Consulta C7 | Pedidos com margem abaixo da média |
| Consulta C8 | Estoque baixo; alerta no painel |
| `adicionar_item_pedido` | Botão de adicionar item no detalhe do pedido |
| `criar_pedido` | Formulário de novo pedido |
| `registrar_pagamento` | Botão de pagamento no detalhe do pedido |
| `cancelar_pedido` | Botão de cancelar |
| `cadastrar_cliente_pf` e `_pj` | Formulário de novo cliente |
| Gatilho de total | Total do pedido atualizado após itens |
| Gatilho PF/PJ | Mensagem em cadastros inválidos |
| Gatilho de status | Fluxo de status; mensagem em transição inválida |
| Verificações 2a a 2g | Tela de integridade |
| Papéis e privilégios (6b, 6c) | Login e permissões por perfil |

As consultas C1 a C8 são executadas como estão no script 05; filtros opcionais são aplicados por cima do resultado, sem alterar o SQL original.

## 7. Autenticação, sessão e permissões

### 7.1 Login

1. O usuário informa nome e senha.
2. A aplicação tenta abrir uma conexão ao banco com essas credenciais.
3. Se o banco aceitar, descobre o papel (`gerente` ou `estagiario`) consultando a pertinência do usuário.
4. Cria uma sessão e redireciona ao painel. Se recusar, mostra erro genérico, sem detalhar se foi usuário ou senha.

### 7.2 Sessão

O cookie guarda apenas um identificador aleatório. O usuário, a senha, o papel e o token CSRF ficam na memória do servidor, associados a esse identificador, com expiração por inatividade (30 minutos). A senha nunca vai para o cookie, para logs ou para o HTML. Cada requisição abre uma conexão com as credenciais da sessão e a fecha ao terminar.

### 7.3 Permissões

| Ação | Gerente | Estagiário |
| --- | --- | --- |
| Listagens, detalhes, relatórios, painel, integridade | Sim | Sim |
| Inserir (clientes, produtos, pedidos, pagamentos etc.) | Sim | Não |
| Remover | Sim | Não |
| Mudar status, cancelar pedido | Sim | Não |

Para o estagiário, a interface esconde os botões de escrita. Mesmo que a requisição seja forçada, o banco responde com falta de permissão, e a aplicação mostra uma mensagem amigável.

## 8. Camada de dados e tratamento de erros

### 8.1 Funções

- `consultar(sql, params)`: devolve uma lista de linhas como dicionários.
- `executar(sql, params)`: executa comandos de escrita e confirma a transação.
- `chamar_procedure(nome, args)`: executa `CALL`; quando há parâmetro OUT, passa `NULL` e devolve o valor.
- Operações com vários comandos (por exemplo, produto e preço inicial) usam um único bloco de transação.
- A conexão fixa o esquema `bem_fluido` no `search_path`.

### 8.2 Tradução de erros

| Situação | Erro do driver | Mensagem ao usuário |
| --- | --- | --- |
| Regra violada em procedure ou gatilho | RaiseException | Texto da própria regra (por exemplo, transição de status inválida) |
| Perfil sem permissão | InsufficientPrivilege | Seu perfil não tem permissão para esta operação |
| Valor duplicado (e-mail, CPF, CNPJ) | UniqueViolation | O dado informado já está cadastrado |
| Registro em uso (RESTRICT) | ForeignKeyViolation | Não é possível remover: há registros que dependem deste |
| Valor fora da regra (CEP, quantidade, preço) | CheckViolation | Valor inválido; confira o formato |
| Campo obrigatório vazio | NotNullViolation | Preencha todos os campos obrigatórios |
| Falha de conexão ou senha | OperationalError | Não foi possível conectar; confira usuário e senha |
| Qualquer outro | Demais exceções | Erro inesperado; a operação foi desfeita |

Mensagens mais específicas usam o nome da restrição que o banco informa (por exemplo, restrição do e-mail do cliente). Erros inesperados são registrados no terminal, nunca exibidos com SQL ou detalhes internos.

## 9. Regras de negócio na aplicação

O banco impõe as regras do esquema e dos gatilhos. A aplicação acrescenta estas, porque o esquema não as impõe:

1. **Custo menor que o preço de venda vigente:** ao vincular fornecedor ou cadastrar novo preço, bloqueia se violar (verificação 2c).
2. **Produto sem fornecedor:** permite cadastrar, mas avisa que ele ficará fora dos relatórios de lucro.
3. **Itens de pedido:** só se adiciona item a pedido `PENDENTE` sem transações; não se remove o último item.
4. **Pagamento:** só para pedido com itens, não cancelado, sem pagamento pendente ou aprovado; o valor é sempre o total do pedido.
5. **Status:** a tela oferece apenas as transições válidas.

| Status atual | Próximos |
| --- | --- |
| PENDENTE | SEPARACAO, CANCELADO |
| SEPARACAO | ENVIADO, CANCELADO |
| ENVIADO | ENTREGUE |
| ENTREGUE e CANCELADO | Nenhum |

6. **Cancelamento:** sempre pela procedure; se o último pagamento estiver aprovado, ela registra um estorno como nova transação.
7. **Formatos:** CPF com 11 dígitos, CNPJ com 14, CEP com 8, apenas números. Não há validação por dígito verificador, porque os dados de teste não a satisfazem.
8. **Estoque:** independente dos pedidos; só aceita novos registros.
9. **Preço do item:** nunca digitado; vem do preço vigente, pela procedure.

## 10. Especificação das telas

### 10.1 Geral

| Rota | Perfil | Função | Objetos |
| --- | --- | --- | --- |
| `/login` | Todos | Entrar e sair | Conexão com o banco |
| `/` | Todos | Painel com indicadores e gráficos | Views e C1, C6, C8 |

### 10.2 Clientes

| Rota | Perfil | Função | Objetos |
| --- | --- | --- | --- |
| `/clientes` | Todos | Lista com tipo, telefones e busca | clientes, PF, PJ, telefones |
| `/clientes/novo` | Gerente | Cadastro PF ou PJ com telefone | `cadastrar_cliente_pf` e `_pj` |
| `/clientes/<id>` | Todos | Dados, telefones e pedidos do cliente | `vw_painel_pedidos` |
| `/clientes/<id>/telefones` | Gerente | Incluir e remover telefone | telefones\_cliente |
| `/clientes/<id>/remover` | Gerente | Remover cliente sem pedidos | clientes |

### 10.3 Produtos e fornecedores

| Rota | Perfil | Função | Objetos |
| --- | --- | --- | --- |
| `/produtos` | Todos | Lista com preço vigente e estoque total | `vw_preco_vigente`, `vw_estoque_atual` |
| `/produtos/novo` | Gerente | Produto com preço inicial, em uma transação | produtos, historico\_precos |
| `/produtos/<id>` | Todos | Histórico de preços, fornecedores e estoque | historico\_precos, fornece, `vw_estoque_atual` |
| `/produtos/<id>/precos` | Gerente | Novo preço (validado contra custos) | historico\_precos |
| `/fornecedores` | Todos | Lista com contatos | fornecedores, contatos\_fornecedor |
| `/fornecedores/novo` | Gerente | Fornecedor com contato | fornecedores, contatos\_fornecedor |
| `/fornecedores/<id>` | Todos | Produtos fornecidos e custos | fornece |
| `/fornecedores/<id>/vinculos` | Gerente | Vincular produto com custo | fornece |

### 10.4 Depósitos e estoque

| Rota | Perfil | Função | Objetos |
| --- | --- | --- | --- |
| `/depositos` | Todos | Lista de depósitos | depositos |
| `/depositos/novo` | Gerente | Novo depósito | depositos |
| `/estoque` | Todos | Estoque atual por produto e depósito, com filtro | `vw_estoque_atual` |
| `/estoque/novo` | Gerente | Novo registro de estoque (histórico preservado) | armazena |

### 10.5 Pedidos

| Rota | Perfil | Função | Objetos |
| --- | --- | --- | --- |
| `/pedidos` | Todos | Lista com filtros por status, tipo de cliente e período | `vw_painel_pedidos` |
| `/pedidos/novo` | Gerente | Cliente, primeiro produto e quantidade | `criar_pedido` |
| `/pedidos/<id>` | Todos | Itens, pagamentos, status e lucro | contem, transacoes\_financeiras, `vw_lucro_itens`, `vw_lucro_pedidos` |
| `/pedidos/<id>/itens` | Gerente | Adicionar item | `adicionar_item_pedido` |
| `/pedidos/<id>/pagamento` | Gerente | Registrar pagamento | `registrar_pagamento` |
| `/pedidos/<id>/status` | Gerente | Avançar para o próximo status | Gatilho de status |
| `/pedidos/<id>/cancelar` | Gerente | Cancelar com estorno automático | `cancelar_pedido` |

### 10.6 Relatórios e integridade

| Rota | Perfil | Função | Objetos |
| --- | --- | --- | --- |
| `/relatorios` | Todos | Índice dos oito relatórios com título de negócio | C1 a C8 |
| `/relatorios/<c>` | Todos | Resultado em tabela; exportação CSV opcional | C1 a C8 |
| `/integridade` | Todos | Verificações 2a a 2g; verde se vazias, vermelho com linhas | Script 04 |

## 11. Remoções

| Entidade | Regra | Se bloqueado |
| --- | --- | --- |
| Cliente | Só sem pedidos; remove junto PF/PJ e telefones | Informa quantos pedidos o cliente tem |
| Telefone, contato de fornecedor | Livre | — |
| Item de pedido | Só em pedido `PENDENTE` sem transações e que não seja o último item | Explica a regra |
| Transação | Só com situação `PENDENTE` ou `RECUSADO` | Sugere cancelar o pedido |
| Pedido | Só sem transações; caso contrário, orientar a cancelar | Sugere cancelar |
| Preço | Não pode deixar o produto sem preço vigente | Explica a regra |
| Vínculo de fornecimento | Livre | — |
| Produto, fornecedor, depósito | Só se não estiverem em uso (RESTRICT) | Lista o que os referencia |
| Registro de estoque | Não é removível | — |

Todas as remoções pedem confirmação. Nos dados de teste, produtos, fornecedores e depósitos estão todos em uso; para demonstrar a remoção deles, cadastre um novo e remova em seguida.

## 12. Painel e gráficos

- **Indicadores:** pedidos por status, faturamento aprovado, clientes e produtos.
- **Gráfico de barras:** faturamento por tipo de cliente e forma de pagamento (C1).
- **Gráfico de barras:** lucro e margem por categoria (C6).
- **Alerta:** produtos com estoque total abaixo de dez unidades (C8).

Os dados vão do servidor ao Chart.js por JSON no próprio template. O Chart.js é um arquivo local, sem CDN.

## 13. Segurança

- Todas as consultas usam parâmetros; nenhuma monta SQL com texto do usuário.
- Formulários de escrita levam um token CSRF, verificado em todo POST.
- Cookie `HttpOnly` e `SameSite=Lax`; chave secreta lida de variável de ambiente.
- Senhas só em memória do servidor; nunca em arquivos, logs ou páginas.
- Escrita exige papel gerente na rota e no banco.
- Modo de depuração desligado durante a apresentação.
- Os usuários de teste (`mariana` e `pedro`) têm senhas simples e são apenas para fins acadêmicos.

## 14. Configuração e execução

### 14.1 Requisitos

Python 3.14.3 e PostgreSQL 14 ou superior (as procedures usam parâmetros OUT).

### 14.2 Banco

Abra o banco `Bem_Fluido` e execute os scripts na ordem da seção 5.1. Confira que o 04 não retorna linhas nas verificações de integridade.

### 14.3 Aplicação

```
cd bem_fluido_app
python -m venv .venv
.venv\Scripts\activate            (Windows)
source .venv/bin/activate        (Linux e macOS)
pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:5000`. As variáveis `BF_DB_HOST`, `BF_DB_PORT`, `BF_DB_NAME` e `BF_SECRET_KEY` podem ser definidas; sem elas valem `localhost`, `5432`, `Bem_Fluido` e uma chave de desenvolvimento.

O PostgreSQL precisa aceitar autenticação por senha em `localhost` para que o login por usuário do banco funcione.

### 14.4 Usuários de teste

| Usuário | Senha | Perfil |
| --- | --- | --- |
| mariana | 123 | Gerente |
| pedro | 321 | Estagiário |

## 15. Plano de testes

| Caso | Esperado |
| --- | --- |
| Login com mariana e com pedro | Entram; o menu reflete o perfil |
| Login com senha errada | Mensagem genérica, sem sessão |
| Pedro tenta inserir ou remover (inclusive forçando a requisição) | Recusado com mensagem de permissão |
| Novo pedido pela interface | Pedido `PENDENTE` com um item e total correto |
| Novo pedido com produto inválido ou quantidade zero | Nada é criado |
| Pagamento duplicado ou forma inválida | Mensagem da regra |
| Cancelar pedido enviado | Recusado pelo gatilho |
| Cancelar pedido em separação com pagamento aprovado | Cancelado e estorno registrado |
| Cliente PF e PJ com e-mail ou CPF repetido | Erro amigável, sem cliente solto |
| Remover cliente com pedidos | Bloqueado com explicação |
| Remover cliente sem pedidos | Removido com PF/PJ e telefones |
| Relatórios C1 a C8 | Resultados iguais aos do script 05 |
| Tela de integridade após uso | Verificações vazias |

Ao final de cada bateria de testes, rode o script 04 diretamente no banco e compare.

## 16. Cronograma e prioridades

| Fase | Entrega | Marco |
| --- | --- | --- |
| 1. Preparação | Banco restaurado, ambiente virtual, estrutura de pastas, teste de conexão com os dois usuários | Os dois conectam |
| 2. Login | Tela de login, sessão, papel, CSRF, menu | Entrar e sair funcionam |
| 3. Leitura | Listagens e detalhes | Telas abrem para os dois perfis |
| 4. Relatórios | C1 a C8 e detalhe de pedido com lucro | Resultados batem com o script 05 |
| 5. Cadastros | Clientes, produtos, fornecedores, depósitos, estoque | Script 04 segue limpo |
| 6. Pedido | Criar, itens, pagamento, status, cancelar | Totais e estornos corretos |
| 7. Remoções | Regras e mensagens da seção 11 | Nenhum erro bruto chega ao usuário |
| 8. Extras | Painel e gráficos, integridade, filtros, CSV | Cada extra demonstrável |
| 9. Entrega | README, teste em pasta limpa, ensaio da apresentação | Roda do zero |

**Com 2 dias:** fases 1 a 4 e metade da 5 no primeiro dia; o restante da 5, a 6, a 7 e um gráfico no segundo; README ao final. **Com 4 dias:** uma a duas fases por dia, com os extras no penúltimo e a entrega no último.

**Ordem de corte, se faltar tempo:** exportação CSV, filtros, gráficos adicionais. Não cortar: login por perfil, fluxo de pedido, relatórios e tela de integridade.

## 17. Roteiro de demonstração

1. Mostrar a ordem dos scripts e o resultado do 04.
2. Entrar como pedro: navegar, abrir relatórios e tentar escrever; o banco nega.
3. Entrar como mariana: painel com gráficos.
4. Cadastrar um cliente PF e tentar repetir o CPF.
5. Criar um pedido, adicionar itens e registrar o pagamento.
6. Avançar o status e tentar uma transição inválida.
7. Cancelar um pedido com pagamento aprovado e mostrar o estorno.
8. Tentar remover cliente com pedidos (bloqueio) e sem pedidos (sucesso).
9. Mostrar a tela de integridade vazia.
10. Mostrar um relatório e relacioná-lo à consulta da etapa 5.

## 18. Riscos e questões em aberto

| Risco ou questão | Mitigação |
| --- | --- |
| Nome do banco com maiúsculas | Documentar; usar `Bem_Fluido` sem aspas na aplicação e com aspas no SQL |
| Cadeia de scripts na ordem errada | README com a ordem; 06b idempotente |
| Reinício do servidor perde as sessões | Esperado; basta entrar de novo; evitar o recarregamento automático na apresentação |
| Autenticação do PostgreSQL por senha local | Conferir a configuração do servidor antes da apresentação |
| Pagamentos novos ficam `PENDENTE` | Usar os aprovados do povoamento na demonstração; aprovar pagamento fica como melhoria |
| Consultas com `CURRENT_DATE` mudam com o dia | Registrar a data dos resultados do relatório |
| Prazo curto | Seguir a ordem de corte da seção 16 |

**Pergunta em aberto:** o professor considera extra cada item da seção 1.3? A lista foi confirmada como boa, mas a contagem final é dele.
