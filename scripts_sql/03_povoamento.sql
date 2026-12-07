-- =====================================================================
-- Bem Fluído | Etapa 3: povoamento
-- Pré-requisito: criar o esquema e executar 02 - gatilhos.sql.
-- Execução: conecte-se ao banco Bem_Fluido pelo Query Tool.
-- Objetivo: inserir pelo menos 10 tuplas em cada relação.
-- =====================================================================

SET search_path TO bem_fluido;

BEGIN;

-- ---------------------------------------------------------------------
-- CLIENTES E SUBTIPOS: códigos 1-10 são PF; códigos 11-20 são PJ.
-- ---------------------------------------------------------------------
INSERT INTO clientes (email, rua, numero, bairro, cidade, cep) VALUES
('ana.souza@email.com',        'Rua Barão de Studart',     '1200', 'Aldeota',          'Fortaleza',  '60120001'),
('bruno.lima@email.com',       'Av. Santos Dumont',        '3040', 'Aldeota',          'Fortaleza',  '60150160'),
('carla.mendes@email.com',     'Rua Silva Jatahy',         '455',  'Meireles',         'Fortaleza',  '60165070'),
('diego.alves@email.com',      'Av. da Universidade',      '2853', 'Benfica',          'Fortaleza',  '60020181'),
('elisa.farias@email.com',     'Rua Carlos Vasconcelos',   '780',  'Aldeota',          'Fortaleza',  '60115170'),
('fabio.costa@email.com',      'Av. Washington Soares',    '1321', 'Edson Queiroz',    'Fortaleza',  '60811341'),
('gabriela.nunes@email.com',   'Rua João Cordeiro',        '98',   'Praia de Iracema', 'Fortaleza',  '60110120'),
('heitor.araujo@email.com',    'Av. Luiz Gonzaga',         '1850', 'Pajuçara',         'Maracanaú',  '61900010'),
('isabela.rocha@email.com',    'Rua das Palmeiras',        '612',  'Centro',           'Eusébio',    '61760000'),
('joao.pereira@email.com',     'Av. Dom Luís',             '500',  'Aldeota',          'Fortaleza',  '60160230'),
('contato@technordeste.com.br','Av. Desembargador Moreira','2120', 'Aldeota',          'Fortaleza',  '60170002'),
('vendas@gamesecia.com.br',    'Rua Pe. Valdevino',        '410',  'Joaquim Távora',   'Fortaleza',  '60135040'),
('ola@studiopixel.com.br',     'Rua Ana Bilhar',           '1500', 'Meireles',         'Fortaleza',  '60160110'),
('adm@clinicavidaplena.com.br','Av. Heráclito Graça',      '900',  'Centro',           'Fortaleza',  '60140061'),
('fiscal@contabilhorizonte.com','Rua Floriano Peixoto',    '300',  'Centro',           'Fortaleza',  '60025130'),
('obras@construtoramarazul.com','Av. Beira Mar',           '3980', 'Meireles',         'Fortaleza',  '60165121'),
('gerencia@levelup.com.br',    'Rua Tibúrcio Cavalcante',  '77',   'Meireles',         'Fortaleza',  '60125100'),
('hello@ventonorte.digital',   'Av. Santos Dumont',        '1789', 'Aldeota',          'Fortaleza',  '60150160'),
('secretaria@colegiosaber.com','Rua Pereira Filgueiras',   '150',  'Aldeota',          'Fortaleza',  '60160140'),
('noc@conectafibra.com.br',    'Av. Oliveira Paiva',       '2250', 'Cidade dos Funcionários','Fortaleza','60822130');

INSERT INTO pessoas_fisicas (cod_cliente, nome, cpf) VALUES
(1,  'Ana Souza',        '11122233344'),
(2,  'Bruno Lima',       '22233344455'),
(3,  'Carla Mendes',     '33344455566'),
(4,  'Diego Alves',      '44455566677'),
(5,  'Elisa Farias',     '55566677788'),
(6,  'Fábio Costa',      '66677788899'),
(7,  'Gabriela Nunes',   '77788899900'),
(8,  'Heitor Araújo',    '88899900011'),
(9,  'Isabela Rocha',    '99900011122'),
(10, 'João Pereira',     '00011122233');

INSERT INTO pessoas_juridicas (cod_cliente, razao_social, cnpj) VALUES
(11, 'Tech Nordeste Informática Ltda',      '12345678000101'),
(12, 'Games & Cia Comércio Ltda',           '23456789000102'),
(13, 'Studio Pixel Design ME',              '34567890000103'),
(14, 'Clínica Vida Plena S/S',              '45678901000104'),
(15, 'Escritório Contábil Horizonte Ltda',  '56789012000105'),
(16, 'Construtora Mar Azul S/A',            '67890123000106'),
(17, 'Lan House Level Up Ltda',             '78901234000107'),
(18, 'Agência Vento Norte Digital Ltda',    '89012345000108'),
(19, 'Colégio Saber Ltda',                  '90123456000109'),
(20, 'Provedor Conecta Fibra Ltda',         '01234567000110');

INSERT INTO telefones_cliente (cod_cliente, telefone) VALUES
(1,  '(85) 98801-1001'), (1,  '(85) 3232-1001'),
(2,  '(85) 98802-1002'),
(3,  '(85) 98803-1003'),
(4,  '(85) 98804-1004'),
(5,  '(85) 98805-1005'), (5,  '(85) 3233-1005'),
(6,  '(85) 98806-1006'),
(7,  '(85) 98807-1007'),
(8,  '(85) 98808-1008'),
(9,  '(85) 98809-1009'),
(10, '(85) 98810-1010'),
(11, '(85) 3255-2011'),   (11, '(85) 98811-2011'),
(12, '(85) 3255-2012'),
(13, '(85) 3255-2013'),
(14, '(85) 3255-2014'),
(15, '(85) 3255-2015'),
(16, '(85) 3255-2016'),
(17, '(85) 3255-2017'),
(18, '(85) 3255-2018'),
(19, '(85) 3255-2019'),
(20, '(85) 3255-2020');

-- ---------------------------------------------------------------------
-- FORNECEDORES E CONTATOS.
-- ---------------------------------------------------------------------
INSERT INTO fornecedores (razao_social, cnpj, telefone, email, rua, numero, bairro, cidade, cep) VALUES
('Distribuidora TechParts Ltda',   '98765432000111', '(11) 3000-1001', 'vendas@techparts.com.br',   'Av. Paulista',        '1000', 'Bela Vista',   'São Paulo',      '01310100'),
('NordHard Importadora Ltda',      '87654321000122', '(92) 3000-1002', 'comercial@nordhard.com.br', 'Av. Djalma Batista',  '500',  'Chapada',      'Manaus',         '69050010'),
('Global Chips Comércio Ltda',     '76543210000133', '(85) 3000-1003', 'contato@globalchips.com.br','Rua Dr. Gilberto Studart','250','Cocó',        'Fortaleza',      '60192215'),
('MegaCore Distribuição S/A',      '65432109000144', '(41) 3000-1004', 'pedidos@megacore.com.br',   'Rua XV de Novembro',  '800',  'Centro',       'Curitiba',       '80020310'),
('Silício Brasil Eletrônicos',     '54321098000155', '(81) 3000-1005', 'vendas@silicio.com.br',     'Av. Boa Viagem',      '2200', 'Boa Viagem',   'Recife',         '51021000'),
('PowerGear Suprimentos Ltda',     '43210987000166', '(19) 3000-1006', 'atacado@powergear.com.br',  'Av. Norte-Sul',       '1500', 'Centro',       'Campinas',       '13015904'),
('FlowCool Refrigeração Digital',  '32109876000177', '(47) 3000-1007', 'sales@flowcool.com.br',     'Rua do Príncipe',     '350',  'Centro',       'Joinville',      '89201001'),
('ByteSul Atacado Ltda',           '21098765000188', '(31) 3000-1008', 'comercial@bytesul.com.br',  'Av. Afonso Pena',     '3000', 'Funcionários', 'Belo Horizonte', '30130010'),
('Ápice Hardware Ltda',            '10987654000199', '(85) 3000-1009', 'contato@apicehw.com.br',    'Av. Santos Dumont',   '2800', 'Aldeota',      'Fortaleza',      '60150162'),
('Carioca Periféricos S/A',        '09876543000100', '(21) 3000-1010', 'vendas@cariocaperif.com.br','Av. Rio Branco',      '120',  'Centro',       'Rio de Janeiro', '20040020');

INSERT INTO contatos_fornecedor (cod_fornecedor, seq_contato, nome_representante, cargo, telefone, email) VALUES
(1,  1, 'Marcos Tavares',    'Gerente Comercial',   '(11) 98100-0001', 'marcos@techparts.com.br'),
(1,  2, 'Luciana Prado',     'Analista de Vendas',  '(11) 98100-0002', 'luciana@techparts.com.br'),
(2,  1, 'Rafael Monteiro',   'Executivo de Contas', '(92) 98100-0003', 'rafael@nordhard.com.br'),
(3,  1, 'Patrícia Gomes',    'Diretora Comercial',  '(85) 98100-0004', 'patricia@globalchips.com.br'),
(3,  2, 'Sérgio Ramos',      'Logística',           '(85) 98100-0005', 'sergio@globalchips.com.br'),
(4,  1, 'Henrique Duarte',   'Gerente de Contas',   '(41) 98100-0006', 'henrique@megacore.com.br'),
(5,  1, 'Tatiana Lopes',     'Representante',       '(81) 98100-0007', 'tatiana@silicio.com.br'),
(6,  1, 'Wellington Cruz',   'Gerente Comercial',   '(19) 98100-0008', 'wellington@powergear.com.br'),
(7,  1, 'Débora Fontes',     'Engenheira de Vendas','(47) 98100-0009', 'debora@flowcool.com.br'),
(8,  1, 'Otávio Brandão',    'Atendimento B2B',     '(31) 98100-0010', 'otavio@bytesul.com.br'),
(9,  1, 'Renata Veras',      'Gerente Comercial',   '(85) 98100-0011', 'renata@apicehw.com.br'),
(10, 1, 'Caio Medeiros',     'Representante',       '(21) 98100-0012', 'caio@cariocaperif.com.br'),
(10, 2, 'Beatriz Salgado',   'Financeiro',          '(21) 98100-0013', 'beatriz@cariocaperif.com.br');

-- ---------------------------------------------------------------------
-- PRODUTOS E HISTÓRICO DE PREÇOS.
-- ---------------------------------------------------------------------
INSERT INTO produtos (nome, desc_tecnica, fabricante, categoria) VALUES
('Processador Ryzen 5 5600',          '6 núcleos/12 threads, 3.5 GHz (até 4.4 GHz), soquete AM4, 65W',            'AMD',          'Processador'),
('Processador Core i5-12400F',        '6 núcleos/12 threads, até 4.4 GHz, soquete LGA1700, sem vídeo integrado',   'Intel',        'Processador'),
('Placa de Vídeo RTX 4060 8GB',       '8 GB GDDR6, 128 bits, DLSS 3, saída HDMI/DisplayPort',                      'Gigabyte',     'Placa de Vídeo'),
('Placa-mãe B550M',                   'Micro-ATX, soquete AM4, DDR4, 1x M.2 NVMe, PCIe 4.0',                       'ASUS',         'Placa-mãe'),
('Memória RAM DDR4 16GB 3200MHz',     'Módulo único 16 GB, CL16, 1.35V, DIMM',                                     'Kingston',     'Memória RAM'),
('SSD NVMe 1TB',                      'M.2 2280, PCIe 3.0 x4, leitura até 3400 MB/s',                              'Western Digital','Armazenamento'),
('SSD SATA 480GB',                    '2.5 polegadas, SATA III, leitura até 500 MB/s',                             'Kingston',     'Armazenamento'),
('Fonte 650W 80 Plus Bronze',         'ATX, 650W, PFC ativo, cabos não modulares',                                 'Corsair',      'Fonte'),
('Gabinete Gamer ATX com Vidro',      'Mid tower ATX, painel lateral de vidro temperado, 3 fans RGB',              'Redragon',     'Gabinete'),
('Water Cooler 240mm',                'Radiador 240 mm, 2 fans de 120 mm, compatível AM4/AM5/LGA1700',             'Corsair',      'Refrigeração'),
('Cooler para CPU a Ar',              'Heatpipes de cobre, fan 120 mm PWM, compatível AM4/LGA1700',                'Cooler Master','Refrigeração'),
('Monitor 24" 144Hz',                 'IPS Full HD, 144 Hz, 1 ms, FreeSync, HDMI/DisplayPort',                     'LG',           'Monitor'),
('Pasta Térmica 4g',                  'Composto térmico de alta condutividade, seringa de 4 g',                    'Arctic',       'Acessórios'),
('Teclado Mecânico ABNT2',            'Switch blue, layout ABNT2, iluminação LED, cabo USB',                       'Redragon',     'Periféricos');

INSERT INTO historico_precos (cod_produto, data_vigencia, valor_venda) VALUES
(1,  '2026-01-10',  999.90), (1,  '2026-06-01',  949.90), (1,  '2026-09-01',  899.90),
(2,  '2026-01-10',  899.90), (2,  '2026-08-01',  849.90),
(3,  '2026-01-10', 2599.90), (3,  '2026-07-15', 2499.90), (3,  '2026-10-01', 2399.90),
(4,  '2026-01-10',  649.90),
(5,  '2026-01-10',  219.90), (5,  '2026-09-01',  189.90),
(6,  '2026-01-10',  459.90), (6,  '2026-08-15',  429.90),
(7,  '2026-01-10',  229.90),
(8,  '2026-01-10',  379.90), (8,  '2026-09-10',  359.90),
(9,  '2026-01-10',  279.90),
(10, '2026-01-10',  599.90), (10, '2026-10-01',  549.90),
(11, '2026-01-10',  129.90),
(12, '2026-01-10',  949.90), (12, '2026-09-15',  899.90),
(13, '2026-01-10',   24.90),
(14, '2026-01-10',  219.90);

-- ---------------------------------------------------------------------
-- DEPÓSITOS.
-- ---------------------------------------------------------------------
INSERT INTO depositos (nome, rua, numero, bairro, cidade, cep) VALUES
('Centro de Distribuição Central', 'Av. Francisco Sá',        '2100', 'Jacarecanga',          'Fortaleza',               '60010510'),
('Depósito Aldeota',               'Rua Pereira Filgueiras',  '330',  'Aldeota',              'Fortaleza',               '60160140'),
('CD Maracanaú',                   'Av. Contorno Norte',      '1500', 'Distrito Industrial',  'Maracanaú',               '61939000'),
('Depósito Eusébio',               'Rodovia CE-040',          'Km 12','Centro',               'Eusébio',                 '61760000'),
('Depósito Caucaia',               'Av. Principal',           '850',  'Centro',               'Caucaia',                 '61600000'),
('Depósito Messejana',             'Av. Washington Soares',   '4500', 'Messejana',            'Fortaleza',               '60840285'),
('Depósito Sul Fortaleza',         'Av. Aguanambi',           '1800', 'Fátima',               'Fortaleza',               '60415080'),
('CD Pecém',                       'Rodovia CE-422',          'Km 5', 'Pecém',                'São Gonçalo do Amarante', '62674000'),
('Depósito Recife',                'Av. Cruz Cabugá',         '900',  'Santo Amaro',          'Recife',                  '50040000'),
('Depósito São Paulo',             'Rua Vergueiro',           '1200', 'Liberdade',            'São Paulo',               '01504000');

-- ---------------------------------------------------------------------
-- RELACIONAMENTO FORNECE.
-- ---------------------------------------------------------------------
INSERT INTO fornece (cod_fornecedor, cod_produto, preco_custo) VALUES
(1, 1,   760.00), (1, 2,   715.00), (1, 4,   540.00),
(2, 3,  2050.00), (2, 12,  740.00),
(3, 5,   150.00), (3, 6,   355.00), (3, 7,   180.00),
(4, 1,   775.00), (4, 3,  2080.00),
(5, 2,   722.00), (5, 4,   548.00),
(6, 8,   290.00), (6, 9,   215.00),
(7, 10,  430.00), (7, 11,   95.00), (7, 13,   14.00),
(8, 14,  160.00), (8, 5,   155.00),
(9, 6,   360.00), (9, 12,  745.00),
(10, 10, 435.00), (10, 11,  98.00), (10, 13,  13.50), (10, 9, 220.00);

-- ---------------------------------------------------------------------
-- RELACIONAMENTO ARMAZENA.
-- ---------------------------------------------------------------------
INSERT INTO armazena (cod_produto, cod_deposito, data_hora_registro, qtd_estoque) VALUES
(1,  1, '2026-09-01 08:00', 40),  (1,  1, '2026-10-15 08:00', 32),  (1,  1, '2026-11-05 08:00', 28),
(1,  2, '2026-09-01 08:00', 15),  (1,  2, '2026-11-05 08:00', 11),
(2,  1, '2026-09-01 08:00', 35),  (2,  1, '2026-11-05 08:00', 24),
(3,  1, '2026-09-01 08:00', 20),  (3,  1, '2026-10-15 08:00', 14),  (3,  1, '2026-11-05 08:00', 6),
(3,  3, '2026-09-01 08:00', 12),  (3,  3, '2026-11-05 08:00', 9),
(4,  2, '2026-09-01 08:00', 25),  (4,  2, '2026-11-05 08:00', 19),
(5,  1, '2026-09-01 08:00', 120), (5,  1, '2026-10-15 08:00', 96),  (5,  1, '2026-11-05 08:00', 70),
(6,  4, '2026-09-01 08:00', 60),  (6,  4, '2026-11-05 08:00', 45),
(7,  4, '2026-09-01 08:00', 50),  (7,  4, '2026-11-05 08:00', 34),
(8,  5, '2026-09-01 08:00', 30),  (8,  5, '2026-11-05 08:00', 22),
(9,  5, '2026-09-01 08:00', 18),  (9,  5, '2026-11-05 08:00', 0),
(10, 6, '2026-09-01 08:00', 22),  (10, 6, '2026-11-05 08:00', 15),
(11, 6, '2026-09-01 08:00', 40),  (11, 6, '2026-11-05 08:00', 33),
(12, 7, '2026-09-01 08:00', 45),  (12, 7, '2026-11-05 08:00', 17),
(13, 8, '2026-09-01 08:00', 200), (13, 8, '2026-11-05 08:00', 180),
(14, 9, '2026-09-01 08:00', 70),  (14, 9, '2026-11-05 08:00', 52),
(14, 10,'2026-11-05 08:00', 25);

-- ---------------------------------------------------------------------
-- PEDIDOS. O valor_total será atualizado pelo gatilho após inserir os itens.
-- ---------------------------------------------------------------------
INSERT INTO pedidos (cod_cliente, data_solicitacao, status_logistico) VALUES
(1,  '2026-09-03 10:15', 'ENTREGUE'),
(11, '2026-09-05 14:30', 'ENTREGUE'),
(2,  '2026-09-12 09:05', 'ENTREGUE'),
(12, '2026-09-18 16:45', 'ENTREGUE'),
(3,  '2026-09-25 11:20', 'ENTREGUE'),
(13, '2026-10-02 13:10', 'ENTREGUE'),
(4,  '2026-10-05 19:40', 'ENTREGUE'),
(14, '2026-10-09 08:55', 'ENVIADO'),
(5,  '2026-10-14 15:25', 'ENTREGUE'),
(17, '2026-10-18 10:00', 'ENVIADO'),
(6,  '2026-10-22 21:10', 'CANCELADO'),
(1,  '2026-10-27 12:35', 'ENVIADO'),
(15, '2026-11-02 09:45', 'SEPARACAO'),
(8,  '2026-11-04 17:20', 'SEPARACAO'),
(11, '2026-11-06 14:05', 'PENDENTE'),
(7,  '2026-11-08 20:30', 'PENDENTE');

-- ---------------------------------------------------------------------
-- ITENS DOS PEDIDOS E TOTAIS.
-- trg_contem_total recalcula valor_total após cada alteração em contem.
-- ---------------------------------------------------------------------
INSERT INTO contem (cod_pedido, cod_produto, qtd_adquirida, pr_unitario)
SELECT v.cod_pedido, v.cod_produto, v.qtd,
       (SELECT hp.valor_venda
        FROM historico_precos hp
        WHERE hp.cod_produto = v.cod_produto
          AND hp.data_vigencia <= p.data_solicitacao::date
        ORDER BY hp.data_vigencia DESC
        LIMIT 1)
FROM (VALUES
    (1, 1, 1), (1, 4, 1), (1, 5, 2), (1, 6, 1), (1, 8, 1),
    (2, 7, 10), (2, 5, 10), (2, 12, 5),
    (3, 3, 1), (3, 13, 1),
    (4, 14, 5), (4, 12, 3), (4, 9, 4),
    (5, 2, 1), (5, 4, 1), (5, 5, 1), (5, 11, 1),
    (6, 3, 2), (6, 12, 2),
    (7, 10, 1), (7, 13, 2),
    (8, 12, 4), (8, 14, 4), (8, 7, 4),
    (9, 6, 1), (9, 5, 2),
    (10, 3, 4), (10, 2, 4), (10, 4, 4), (10, 8, 4),
    (11, 9, 1), (11, 8, 1),
    (12, 14, 1), (12, 12, 1),
    (13, 12, 6), (13, 7, 6),
    (14, 1, 1), (14, 11, 1),
    (15, 6, 8), (15, 5, 8),
    (16, 3, 1)
) AS v(cod_pedido, cod_produto, qtd)
JOIN pedidos p ON p.cod_pedido = v.cod_pedido;

-- ---------------------------------------------------------------------
-- TRANSAÇÕES FINANCEIRAS, com datas relativas à solicitação dos pedidos.
-- ---------------------------------------------------------------------
INSERT INTO transacoes_financeiras
    (cod_pedido, forma_pagamento, situacao_pagamento, valor, data_transacao)
SELECT v.cod_pedido, v.forma, v.situacao, p.valor_total,
       p.data_solicitacao + v.atraso::interval
FROM (VALUES
    (1,  'PIX',            'APROVADO',  '5 minutes'),
    (2,  'BOLETO',         'APROVADO',  '2 days'),
    (3,  'CARTAO_CREDITO', 'APROVADO',  '10 minutes'),
    (4,  'TRANSFERENCIA',  'APROVADO',  '1 day'),
    (5,  'CARTAO_CREDITO', 'RECUSADO',  '3 minutes'),
    (5,  'PIX',            'APROVADO',  '25 minutes'),
    (6,  'BOLETO',         'APROVADO',  '3 days'),
    (7,  'CARTAO_DEBITO',  'APROVADO',  '2 minutes'),
    (8,  'TRANSFERENCIA',  'APROVADO',  '1 day'),
    (9,  'PIX',            'APROVADO',  '4 minutes'),
    (10, 'BOLETO',         'APROVADO',  '2 days'),
    (11, 'CARTAO_CREDITO', 'APROVADO',  '6 minutes'),
    (11, 'CARTAO_CREDITO', 'ESTORNADO', '2 days'),
    (12, 'PIX',            'APROVADO',  '3 minutes'),
    (13, 'BOLETO',         'APROVADO',  '2 days'),
    (14, 'CARTAO_CREDITO', 'APROVADO',  '8 minutes'),
    (15, 'BOLETO',         'PENDENTE',  '1 minute'),
    (16, 'PIX',            'PENDENTE',  '1 minute')
) AS v(cod_pedido, forma, situacao, atraso)
JOIN pedidos p ON p.cod_pedido = v.cod_pedido;

COMMIT;