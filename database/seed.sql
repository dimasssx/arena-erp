-- =============================================================================
-- ArenaERP - Seed de Dados Realistas (1a VA + Base Historica p/ 2a VA)
-- Execute no SQL Editor do Supabase APOS rodar `database/schema.sql`.
-- =============================================================================
-- ATENCAO:
-- Este script limpa os dados anteriores e repopula todas as tabelas de forma
-- 100% consistente (estoques, movimentacoes append-only, historico de reservas,
-- custos no momento da venda e lancamentos financeiros).
-- =============================================================================

BEGIN;

TRUNCATE TABLE
    lancamentos_financeiros,
    venda_itens,
    vendas,
    manutencoes,
    reserva_materiais,
    reserva_historico_status,
    reservas,
    movimentacoes_estoque,
    compra_itens,
    compras,
    materiais_aluguel,
    produtos,
    campos,
    fornecedores,
    clientes
RESTART IDENTITY CASCADE;

DO $$
DECLARE
    v_user CONSTANT VARCHAR(255) := 'gestor@arenaerp.com';

    -- Clientes
    c_carlos INT;
    c_mariana INT;
    c_joao INT;
    c_pedro INT;
    c_lucas INT;    -- inadimplente 1 (para testar bloqueio!)
    c_rafael INT;   -- inadimplente 2 (para testar bloqueio!)
    c_bruno INT;
    c_camila INT;
    c_thiago INT;
    c_diego INT;

    -- Fornecedores
    f_bebidas INT;
    f_snacks INT;
    f_esportes INT;
    f_manut INT;

    -- Campos
    cp_1 INT;
    cp_2 INT;
    cp_3 INT;

    -- Produtos
    p_agua INT;
    p_gatorade INT;
    p_cerveja INT;
    p_refri INT;
    p_energetico INT;
    p_espetinho INT;
    p_batata INT;
    p_salgado INT;
    p_meiao INT;
    p_luva INT;
    p_gelo INT;

    -- Materiais de aluguel
    m_bola INT;
    m_colete INT;
    m_luva_alug INT;
    m_bomba INT;

    -- Variaveis auxiliares
    v_compra_id INT;
    v_compra_total NUMERIC(12, 2);
    v_res_id INT;
    v_man_id INT;
    v_venda_id INT;
    v_venda_total NUMERIC(12, 2);
    v_saldo NUMERIC(10, 2);
    v_custo NUMERIC(10, 2);
    v_preco NUMERIC(10, 2);

    -- Auxiliares de loop
    rec RECORD;
    item_rec RECORD;
    v_res_ativa_comanda INT;
    v_res_venda_id INT;
BEGIN
    -- =========================================================================
    -- 1. CLIENTES (10 clientes: 5 mensalistas, 5 avulsos)
    -- =========================================================================
    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Carlos Eduardo Silva', '123.456.789-09', '(87) 99911-1001', 'carlos.silva@email.com', 'MENSALISTA', 10, TRUE, NOW() - INTERVAL '45 days')
    RETURNING id INTO c_carlos;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Mariana Almeida Costa', '234.567.890-92', '(87) 99911-1002', 'mariana.costa@email.com', 'MENSALISTA', 15, TRUE, NOW() - INTERVAL '42 days')
    RETURNING id INTO c_mariana;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Joao Victor Santos', '345.678.901-75', '(87) 99911-1003', 'joao.santos@email.com', 'MENSALISTA', 5, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO c_joao;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Pedro Henrique Lima', '456.789.012-49', '(87) 99911-1004', 'pedro.lima@email.com', 'AVULSO', NULL, TRUE, NOW() - INTERVAL '38 days')
    RETURNING id INTO c_pedro;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Lucas Ferreira (Inadimplente Teste)', '567.890.123-03', '(87) 99911-1005', 'lucas.ferreira@email.com', 'MENSALISTA', 5, TRUE, NOW() - INTERVAL '35 days')
    RETURNING id INTO c_lucas;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Rafael Mendes (Inadimplente Teste)', '678.901.234-69', '(87) 99911-1006', 'rafael.mendes@email.com', 'AVULSO', NULL, TRUE, NOW() - INTERVAL '34 days')
    RETURNING id INTO c_rafael;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Bruno Oliveira', '789.012.345-05', '(87) 99911-1007', 'bruno.oliveira@email.com', 'MENSALISTA', 20, TRUE, NOW() - INTERVAL '32 days')
    RETURNING id INTO c_bruno;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Camila Rocha', '890.123.456-42', '(87) 99911-1008', 'camila.rocha@email.com', 'AVULSO', NULL, TRUE, NOW() - INTERVAL '30 days')
    RETURNING id INTO c_camila;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Thiago Barbosa', '901.234.567-70', '(87) 99911-1009', 'thiago.barbosa@email.com', 'AVULSO', NULL, TRUE, NOW() - INTERVAL '28 days')
    RETURNING id INTO c_thiago;

    INSERT INTO clientes (nome, cpf_cnpj, telefone, email, tipo, dia_vencimento_mensalidade, ativo, created_at)
    VALUES ('Diego Nascimento', '102.938.475-41', '(87) 99911-1010', 'diego.nasc@email.com', 'AVULSO', NULL, TRUE, NOW() - INTERVAL '25 days')
    RETURNING id INTO c_diego;

    -- =========================================================================
    -- 2. FORNECEDORES (4 fornecedores)
    -- =========================================================================
    INSERT INTO fornecedores (razao_social, cnpj, telefone, email, categoria_fornecimento, ativo, created_at)
    VALUES ('Distribuidora de Bebidas Agreste Ltda', '10.234.567/0001-86', '(87) 3761-2001', 'vendas@bebidasagreste.com.br', 'Bebidas e Gelo', TRUE, NOW() - INTERVAL '45 days')
    RETURNING id INTO f_bebidas;

    INSERT INTO fornecedores (razao_social, cnpj, telefone, email, categoria_fornecimento, ativo, created_at)
    VALUES ('Atacadao Snacks & Conveniencia ME', '20.345.678/0001-13', '(87) 3761-2002', 'pedidos@atacadaosnacks.com.br', 'Alimentos e Petiscos', TRUE, NOW() - INTERVAL '45 days')
    RETURNING id INTO f_snacks;

    INSERT INTO fornecedores (razao_social, cnpj, telefone, email, categoria_fornecimento, ativo, created_at)
    VALUES ('SportsPro Artigos Esportivos S/A', '30.456.789/0001-50', '(81) 3321-4003', 'comercial@sportspro.com.br', 'Artigos Esportivos', TRUE, NOW() - INTERVAL '45 days')
    RETURNING id INTO f_esportes;

    INSERT INTO fornecedores (razao_social, cnpj, telefone, email, categoria_fornecimento, ativo, created_at)
    VALUES ('EletroCampo Manutencao & Gramados Ltda', '40.567.890/0001-32', '(87) 3762-9004', 'suporte@eletrocampo.com.br', 'Manutencao e Iluminacao', TRUE, NOW() - INTERVAL '45 days')
    RETURNING id INTO f_manut;

    -- =========================================================================
    -- 3. CAMPOS (3 campos society)
    -- =========================================================================
    INSERT INTO campos (nome, tipo_gramado, valor_hora_avulsa, valor_hora_mensalista, status, created_at)
    VALUES ('Campo Society 01 (Coberto)', 'Sintetico FIFA Pro 60mm', 200.00, 170.00, 'ATIVO', NOW() - INTERVAL '45 days')
    RETURNING id INTO cp_1;

    INSERT INTO campos (nome, tipo_gramado, valor_hora_avulsa, valor_hora_mensalista, status, created_at)
    VALUES ('Campo Society 02 (Principal)', 'Sintetico Monofilamento 50mm', 160.00, 135.00, 'ATIVO', NOW() - INTERVAL '45 days')
    RETURNING id INTO cp_2;

    INSERT INTO campos (nome, tipo_gramado, valor_hora_avulsa, valor_hora_mensalista, status, created_at)
    VALUES ('Campo Society 03 (Arena 7x7)', 'Sintetico Padrao 50mm', 150.00, 125.00, 'ATIVO', NOW() - INTERVAL '45 days')
    RETURNING id INTO cp_3;

    -- =========================================================================
    -- 4. PRODUTOS (11 produtos - estoque comeca em 0 e e alimentado pelas compras)
    -- =========================================================================
    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Agua Mineral 500ml', 'BEBIDA', 'UN', 1.80, 5.00, 0, 24, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_agua;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Isotonico Gatorade 500ml', 'BEBIDA', 'UN', 4.50, 9.00, 0, 15, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_gatorade;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Cerveja Long Neck 330ml', 'BEBIDA', 'UN', 5.20, 11.00, 0, 30, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_cerveja;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Refrigerante Lata 350ml', 'BEBIDA', 'UN', 2.80, 6.50, 0, 20, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_refri;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Energetico Lata 250ml', 'BEBIDA', 'UN', 6.50, 14.00, 0, 12, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_energetico;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Espetinho Misto c/ Farofa', 'SNACK', 'UN', 6.00, 14.00, 0, 15, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_espetinho;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Porcao de Batata Frita 400g', 'SNACK', 'UN', 10.50, 26.00, 0, 10, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_batata;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Salgado Assado (Frango/Carne)', 'SNACK', 'UN', 3.50, 8.00, 0, 12, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_salgado;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Meiao Futebol Society Profissional', 'ARTIGO_ESPORTIVO', 'UN', 18.00, 39.90, 0, 6, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_meiao;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Luva de Goleiro Treino', 'ARTIGO_ESPORTIVO', 'UN', 55.00, 119.90, 0, 4, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_luva;

    INSERT INTO produtos (nome, categoria, unidade, custo_unitario, preco_venda, estoque_atual, estoque_minimo, ativo, created_at)
    VALUES ('Gelo Escama (Saco 10kg)', 'INSUMO', 'UN', 12.00, 0.00, 0, 5, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO p_gelo;

    -- =========================================================================
    -- 5. MATERIAIS DE ALUGUEL (4 itens)
    -- =========================================================================
    INSERT INTO materiais_aluguel (nome, quantidade_total, valor_aluguel, ativo, created_at)
    VALUES ('Bola Society Oficial', 10, 15.00, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO m_bola;

    INSERT INTO materiais_aluguel (nome, quantidade_total, valor_aluguel, ativo, created_at)
    VALUES ('Kit Coletes (14 unidades)', 8, 20.00, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO m_colete;

    INSERT INTO materiais_aluguel (nome, quantidade_total, valor_aluguel, ativo, created_at)
    VALUES ('Par de Luvas de Goleiro (Aluguel)', 6, 15.00, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO m_luva_alug;

    INSERT INTO materiais_aluguel (nome, quantidade_total, valor_aluguel, ativo, created_at)
    VALUES ('Bomba de Ar + Agulha', 4, 5.00, TRUE, NOW() - INTERVAL '40 days')
    RETURNING id INTO m_bomba;

    -- =========================================================================
    -- 6. COMPRAS RECEBIDAS (3 compras historicas -> Estoque + Financeiro)
    -- =========================================================================

    -- COMPRA #1: Bebidas + Gelo (ha 28 dias, PAGA)
    INSERT INTO compras (fornecedor_id, data_compra, data_vencimento_pagamento, valor_total, status, observacao, created_at, created_by)
    VALUES (f_bebidas, CURRENT_DATE - 28, CURRENT_DATE - 13, 0, 'RECEBIDA', 'Reposicao inicial de bebidas do mes - NF 4510', NOW() - INTERVAL '28 days', v_user)
    RETURNING id INTO v_compra_id;

    INSERT INTO compra_itens (compra_id, produto_id, quantidade, custo_unitario, subtotal) VALUES
        (v_compra_id, p_agua,       80, 1.80, 144.00),
        (v_compra_id, p_gatorade,   30, 4.50, 135.00),
        (v_compra_id, p_cerveja,    96, 5.20, 499.20),
        (v_compra_id, p_refri,      60, 2.80, 168.00),
        (v_compra_id, p_energetico, 14, 6.50,  91.00),
        (v_compra_id, p_gelo,       10, 12.00, 120.00);

    SELECT SUM(subtotal) INTO v_compra_total FROM compra_itens WHERE compra_id = v_compra_id;
    UPDATE compras SET valor_total = v_compra_total WHERE id = v_compra_id;

    FOR rec IN SELECT produto_id, quantidade, custo_unitario FROM compra_itens WHERE compra_id = v_compra_id LOOP
        SELECT estoque_atual INTO v_saldo FROM produtos WHERE id = rec.produto_id;
        INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, saldo_anterior, saldo_novo, referencia_modulo, referencia_id, motivo, created_at, created_by)
        VALUES (rec.produto_id, 'ENTRADA_COMPRA', rec.quantidade, v_saldo, v_saldo + rec.quantidade, 'COMPRAS', v_compra_id, 'Recebimento da Compra #' || v_compra_id, NOW() - INTERVAL '28 days', v_user);
        UPDATE produtos SET estoque_atual = v_saldo + rec.quantidade, custo_unitario = rec.custo_unitario WHERE id = rec.produto_id;
    END LOOP;

    INSERT INTO lancamentos_financeiros (tipo, categoria, descricao, origem_modulo, origem_id, fornecedor_id, valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by)
    VALUES ('DESPESA', 'COMPRA_ESTOQUE', 'Compra #' || v_compra_id || ' - Distribuidora de Bebidas Agreste Ltda', 'COMPRAS', v_compra_id, f_bebidas, v_compra_total, CURRENT_DATE - 13, CURRENT_DATE - 14, 'PAGO', 'PIX', NOW() - INTERVAL '28 days', v_user);

    -- COMPRA #2: Snacks (ha 24 dias, PAGA)
    INSERT INTO compras (fornecedor_id, data_compra, data_vencimento_pagamento, valor_total, status, observacao, created_at, created_by)
    VALUES (f_snacks, CURRENT_DATE - 24, CURRENT_DATE - 9, 0, 'RECEBIDA', 'Compra de petiscos e salgados - NF 2208', NOW() - INTERVAL '24 days', v_user)
    RETURNING id INTO v_compra_id;

    INSERT INTO compra_itens (compra_id, produto_id, quantidade, custo_unitario, subtotal) VALUES
        (v_compra_id, p_espetinho, 45,  6.00, 270.00),
        (v_compra_id, p_batata,    25, 10.50, 262.50),
        (v_compra_id, p_salgado,   30,  3.50, 105.00);

    SELECT SUM(subtotal) INTO v_compra_total FROM compra_itens WHERE compra_id = v_compra_id;
    UPDATE compras SET valor_total = v_compra_total WHERE id = v_compra_id;

    FOR rec IN SELECT produto_id, quantidade, custo_unitario FROM compra_itens WHERE compra_id = v_compra_id LOOP
        SELECT estoque_atual INTO v_saldo FROM produtos WHERE id = rec.produto_id;
        INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, saldo_anterior, saldo_novo, referencia_modulo, referencia_id, motivo, created_at, created_by)
        VALUES (rec.produto_id, 'ENTRADA_COMPRA', rec.quantidade, v_saldo, v_saldo + rec.quantidade, 'COMPRAS', v_compra_id, 'Recebimento da Compra #' || v_compra_id, NOW() - INTERVAL '24 days', v_user);
        UPDATE produtos SET estoque_atual = v_saldo + rec.quantidade, custo_unitario = rec.custo_unitario WHERE id = rec.produto_id;
    END LOOP;

    INSERT INTO lancamentos_financeiros (tipo, categoria, descricao, origem_modulo, origem_id, fornecedor_id, valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by)
    VALUES ('DESPESA', 'COMPRA_ESTOQUE', 'Compra #' || v_compra_id || ' - Atacadao Snacks & Conveniencia ME', 'COMPRAS', v_compra_id, f_snacks, v_compra_total, CURRENT_DATE - 9, CURRENT_DATE - 9, 'PAGO', 'TRANSFERENCIA', NOW() - INTERVAL '24 days', v_user);

    -- COMPRA #3: Artigos Esportivos (ha 15 dias, PENDENTE p/ vencer daqui 5 dias)
    INSERT INTO compras (fornecedor_id, data_compra, data_vencimento_pagamento, valor_total, status, observacao, created_at, created_by)
    VALUES (f_esportes, CURRENT_DATE - 15, CURRENT_DATE + 5, 0, 'RECEBIDA', 'Lote de meioes e luvas para a loja - NF 9180', NOW() - INTERVAL '15 days', v_user)
    RETURNING id INTO v_compra_id;

    INSERT INTO compra_itens (compra_id, produto_id, quantidade, custo_unitario, subtotal) VALUES
        (v_compra_id, p_meiao, 12, 18.00, 216.00),
        (v_compra_id, p_luva,   5, 55.00, 275.00);

    SELECT SUM(subtotal) INTO v_compra_total FROM compra_itens WHERE compra_id = v_compra_id;
    UPDATE compras SET valor_total = v_compra_total WHERE id = v_compra_id;

    FOR rec IN SELECT produto_id, quantidade, custo_unitario FROM compra_itens WHERE compra_id = v_compra_id LOOP
        SELECT estoque_atual INTO v_saldo FROM produtos WHERE id = rec.produto_id;
        INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, saldo_anterior, saldo_novo, referencia_modulo, referencia_id, motivo, created_at, created_by)
        VALUES (rec.produto_id, 'ENTRADA_COMPRA', rec.quantidade, v_saldo, v_saldo + rec.quantidade, 'COMPRAS', v_compra_id, 'Recebimento da Compra #' || v_compra_id, NOW() - INTERVAL '15 days', v_user);
        UPDATE produtos SET estoque_atual = v_saldo + rec.quantidade, custo_unitario = rec.custo_unitario WHERE id = rec.produto_id;
    END LOOP;

    INSERT INTO lancamentos_financeiros (tipo, categoria, descricao, origem_modulo, origem_id, fornecedor_id, valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by)
    VALUES ('DESPESA', 'COMPRA_ESTOQUE', 'Compra #' || v_compra_id || ' - SportsPro Artigos Esportivos S/A', 'COMPRAS', v_compra_id, f_esportes, v_compra_total, CURRENT_DATE + 5, NULL, 'PENDENTE', NULL, NOW() - INTERVAL '15 days', v_user);

    -- COMPRA #4: PENDENTE (pronta para o aluno clicar em "Confirmar Recebimento" na apresentacao!)
    INSERT INTO compras (fornecedor_id, data_compra, data_vencimento_pagamento, valor_total, status, observacao, created_at, created_by)
    VALUES (f_bebidas, CURRENT_DATE, CURRENT_DATE + 15, 0, 'PENDENTE', 'Pedido de reposicao urgente (aguardando entrega para demo)', NOW() - INTERVAL '2 hours', v_user)
    RETURNING id INTO v_compra_id;

    INSERT INTO compra_itens (compra_id, produto_id, quantidade, custo_unitario, subtotal) VALUES
        (v_compra_id, p_cerveja,    48, 5.40, 259.20),
        (v_compra_id, p_energetico, 24, 6.60, 158.40),
        (v_compra_id, p_gatorade,   24, 4.60, 110.40);

    SELECT SUM(subtotal) INTO v_compra_total FROM compra_itens WHERE compra_id = v_compra_id;
    UPDATE compras SET valor_total = v_compra_total WHERE id = v_compra_id;

    -- =========================================================================
    -- 7. AJUSTES MANUAIS DE ESTOQUE (2 movimentacoes realistas)
    -- =========================================================================
    SELECT estoque_atual INTO v_saldo FROM produtos WHERE id = p_cerveja;
    INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, saldo_anterior, saldo_novo, referencia_modulo, referencia_id, motivo, created_at, created_by)
    VALUES (p_cerveja, 'AJUSTE_SAIDA', 2, v_saldo, v_saldo - 2, 'ESTOQUE', NULL, 'Avaria: 2 garrafas quebradas ao descarregar caixa', NOW() - INTERVAL '10 days', v_user);
    UPDATE produtos SET estoque_atual = v_saldo - 2 WHERE id = p_cerveja;

    SELECT estoque_atual INTO v_saldo FROM produtos WHERE id = p_gelo;
    INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, saldo_anterior, saldo_novo, referencia_modulo, referencia_id, motivo, created_at, created_by)
    VALUES (p_gelo, 'AJUSTE_SAIDA', 7, v_saldo, v_saldo - 7, 'ESTOQUE', NULL, 'Consumo interno nos freezers do bar durante os jogos da semana', NOW() - INTERVAL '3 days', v_user);
    UPDATE produtos SET estoque_atual = v_saldo - 7 WHERE id = p_gelo;

    -- =========================================================================
    -- 8. RESERVAS + MATERIAIS + HISTORICO APPEND-ONLY + FINANCEIRO
    -- =========================================================================
    -- Helper inline via tabela temporaria de agenda realista (22 reservas)
    CREATE TEMP TABLE tmp_seed_reservas (
        campo_id INT,
        cliente_id INT,
        dias_offset INT,
        h_ini TIME,
        h_fim TIME,
        tipo_res VARCHAR(20),
        val_campo NUMERIC(10, 2),
        qtd_bola INT,
        qtd_colete INT,
        status_final VARCHAR(20),
        fin_status VARCHAR(20),
        fin_fp VARCHAR(30),
        fin_venc_offset INT
    ) ON COMMIT DROP;

    INSERT INTO tmp_seed_reservas VALUES
        -- Historico dos ultimos 25 dias (varios dias da semana e horarios de pico/tarde)
        (cp_1, c_carlos,  -25, '19:00', '20:00', 'MENSALISTA', 170.00, 1, 1, 'CONCLUIDA', 'PAGO',     'PIX',            -20),
        (cp_2, c_pedro,   -24, '20:00', '21:00', 'AVULSA',     160.00, 1, 0, 'CONCLUIDA', 'PAGO',     'CARTAO_DEBITO',  -24),
        (cp_1, c_mariana, -22, '18:00', '19:30', 'MENSALISTA', 255.00, 1, 1, 'CONCLUIDA', 'PAGO',     'PIX',            -18),
        (cp_3, c_camila,  -21, '17:00', '18:00', 'AVULSA',     150.00, 1, 1, 'CONCLUIDA', 'PAGO',     'CARTAO_CREDITO', -21),
        (cp_2, c_joao,    -19, '20:00', '21:30', 'MENSALISTA', 202.50, 1, 0, 'CONCLUIDA', 'PAGO',     'PIX',            -15),
        (cp_1, c_thiago,  -18, '21:00', '22:00', 'AVULSA',     200.00, 0, 1, 'CONCLUIDA', 'PAGO',     'DINHEIRO',       -18),
        (cp_3, c_lucas,   -16, '19:00', '20:00', 'MENSALISTA', 125.00, 1, 1, 'CONCLUIDA', 'ATRASADO', NULL,             -10), -- Inadimplente 1!
        (cp_2, c_rafael,  -14, '20:00', '21:00', 'AVULSA',     160.00, 1, 0, 'CONCLUIDA', 'ATRASADO', NULL,             -14), -- Inadimplente 2!
        (cp_1, c_bruno,   -13, '19:00', '20:00', 'MENSALISTA', 170.00, 1, 1, 'CONCLUIDA', 'PAGO',     'PIX',            -10),
        (cp_2, c_diego,   -12, '18:00', '19:00', 'AVULSA',     160.00, 0, 0, 'NO_SHOW',   'PAGO',     'PIX',            -12),
        (cp_3, c_pedro,   -11, '19:00', '20:00', 'AVULSA',     150.00, 1, 0, 'CANCELADA', 'CANCELADO', NULL,            -11),
        (cp_1, c_carlos,  -10, '19:00', '20:00', 'MENSALISTA', 170.00, 1, 1, 'CONCLUIDA', 'PAGO',     'PIX',             -8),
        (cp_2, c_mariana,  -8, '20:00', '21:00', 'MENSALISTA', 135.00, 1, 0, 'CONCLUIDA', 'PAGO',     'CARTAO_DEBITO',   -6),
        (cp_1, c_joao,     -7, '20:00', '21:00', 'MENSALISTA', 170.00, 1, 1, 'CONCLUIDA', 'PAGO',     'PIX',             -5),
        (cp_3, c_camila,   -6, '16:00', '17:00', 'AVULSA',     150.00, 1, 0, 'CONCLUIDA', 'PAGO',     'PIX',             -6),
        (cp_1, c_thiago,   -5, '21:00', '22:00', 'AVULSA',     200.00, 1, 1, 'CONCLUIDA', 'PAGO',     'CARTAO_CREDITO',  -5),
        (cp_2, c_bruno,    -3, '19:00', '20:30', 'MENSALISTA', 202.50, 1, 1, 'CONCLUIDA', 'PAGO',     'PIX',             -2),
        (cp_1, c_diego,    -2, '18:00', '19:00', 'AVULSA',     200.00, 1, 0, 'CONCLUIDA', 'PAGO',     'DINHEIRO',        -2),
        -- Reservas de HOJE (aparecem na Grade do Dia e servem p/ testar sobreposicao e comanda!)
        (cp_1, c_carlos,    0, '19:00', '20:00', 'MENSALISTA', 170.00, 1, 1, 'EM_ANDAMENTO', 'PENDENTE', NULL,            5),
        (cp_2, c_pedro,     0, '20:00', '21:00', 'AVULSA',     160.00, 1, 0, 'AGENDADA',     'PENDENTE', NULL,            0),
        -- Reservas FUTURAS (amanha e depois)
        (cp_1, c_mariana,   1, '19:00', '20:00', 'MENSALISTA', 170.00, 1, 1, 'AGENDADA',     'PENDENTE', NULL,            7),
        (cp_2, c_joao,      2, '20:00', '21:00', 'MENSALISTA', 135.00, 1, 0, 'AGENDADA',     'PENDENTE', NULL,            8);

    FOR rec IN SELECT * FROM tmp_seed_reservas LOOP
        INSERT INTO reservas (
            campo_id, cliente_id, data_reserva, hora_inicio, hora_fim,
            tipo_reserva, valor_campo, valor_materiais, valor_total,
            status, observacao, created_at, created_by
        )
        VALUES (
            rec.campo_id,
            rec.cliente_id,
            CURRENT_DATE + rec.dias_offset,
            rec.h_ini,
            rec.h_fim,
            rec.tipo_res,
            rec.val_campo,
            (rec.qtd_bola * 15.00) + (rec.qtd_colete * 20.00),
            rec.val_campo + (rec.qtd_bola * 15.00) + (rec.qtd_colete * 20.00),
            rec.status_final,
            'Reserva gerada no seed inicial',
            NOW() + ((rec.dias_offset - 1) || ' days')::INTERVAL,
            v_user
        )
        RETURNING id INTO v_res_id;

        IF rec.dias_offset = 0 AND rec.status_final = 'EM_ANDAMENTO' THEN
            v_res_ativa_comanda := v_res_id;
        END IF;

        -- Materiais da reserva
        IF rec.qtd_bola > 0 THEN
            INSERT INTO reserva_materiais (reserva_id, material_id, quantidade, valor_unitario)
            VALUES (v_res_id, m_bola, rec.qtd_bola, 15.00);
        END IF;
        IF rec.qtd_colete > 0 THEN
            INSERT INTO reserva_materiais (reserva_id, material_id, quantidade, valor_unitario)
            VALUES (v_res_id, m_colete, rec.qtd_colete, 20.00);
        END IF;

        -- Historico de status append-only
        INSERT INTO reserva_historico_status (reserva_id, status_anterior, status_novo, observacao, created_at, created_by)
        VALUES (v_res_id, NULL, 'AGENDADA', 'Reserva criada no sistema.', NOW() + ((rec.dias_offset - 1) || ' days')::INTERVAL, v_user);

        IF rec.status_final IN ('EM_ANDAMENTO', 'CONCLUIDA') THEN
            INSERT INTO reserva_historico_status (reserva_id, status_anterior, status_novo, observacao, created_at, created_by)
            VALUES (v_res_id, 'AGENDADA', 'EM_ANDAMENTO', 'Check-in realizado na recepcao.', NOW() + (rec.dias_offset || ' days')::INTERVAL, v_user);
        END IF;

        IF rec.status_final = 'CONCLUIDA' THEN
            INSERT INTO reserva_historico_status (reserva_id, status_anterior, status_novo, observacao, created_at, created_by)
            VALUES (v_res_id, 'EM_ANDAMENTO', 'CONCLUIDA', 'Partida encerrada e campo liberado.', NOW() + (rec.dias_offset || ' days')::INTERVAL + INTERVAL '1 hour', v_user);
        ELSIF rec.status_final IN ('CANCELADA', 'NO_SHOW') THEN
            INSERT INTO reserva_historico_status (reserva_id, status_anterior, status_novo, observacao, created_at, created_by)
            VALUES (v_res_id, 'AGENDADA', rec.status_final, 'Status atualizado operacionalmente.', NOW() + (rec.dias_offset || ' days')::INTERVAL, v_user);
        END IF;

        -- Lancamento financeiro da reserva (campo)
        INSERT INTO lancamentos_financeiros (
            tipo, categoria, descricao, origem_modulo, origem_id, cliente_id,
            valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by
        )
        VALUES (
            'RECEITA',
            CASE WHEN rec.tipo_res = 'MENSALISTA' THEN 'MENSALIDADE' ELSE 'RESERVA_CAMPO' END,
            'Reserva #' || v_res_id || ' (' || TO_CHAR(CURRENT_DATE + rec.dias_offset, 'DD/MM/YYYY') || ' ' || TO_CHAR(rec.h_ini, 'HH24:MI') || ')',
            'OPERACIONAL',
            v_res_id,
            rec.cliente_id,
            rec.val_campo,
            CURRENT_DATE + rec.fin_venc_offset,
            CASE WHEN rec.fin_status = 'PAGO' THEN CURRENT_DATE + rec.fin_venc_offset ELSE NULL END,
            rec.fin_status,
            rec.fin_fp,
            NOW() + ((rec.dias_offset - 1) || ' days')::INTERVAL,
            v_user
        );

        -- Lancamento financeiro dos materiais, se houver
        IF ((rec.qtd_bola * 15.00) + (rec.qtd_colete * 20.00)) > 0 THEN
            INSERT INTO lancamentos_financeiros (
                tipo, categoria, descricao, origem_modulo, origem_id, cliente_id,
                valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by
            )
            VALUES (
                'RECEITA',
                'ALUGUEL_MATERIAL',
                'Aluguel de materiais - Reserva #' || v_res_id,
                'OPERACIONAL',
                v_res_id,
                rec.cliente_id,
                (rec.qtd_bola * 15.00) + (rec.qtd_colete * 20.00),
                CURRENT_DATE + rec.fin_venc_offset,
                CASE WHEN rec.fin_status = 'PAGO' THEN CURRENT_DATE + rec.fin_venc_offset ELSE NULL END,
                rec.fin_status,
                rec.fin_fp,
                NOW() + ((rec.dias_offset - 1) || ' days')::INTERVAL,
                v_user
            );
        END IF;
    END LOOP;

    -- =========================================================================
    -- 9. MANUTENCOES DE CAMPOS (1 concluida paga + 1 agendada amanha bloqueando horario)
    -- =========================================================================
    INSERT INTO manutencoes (campo_id, data_inicio, hora_inicio, data_fim, hora_fim, descricao, custo, status, created_at, created_by)
    VALUES (cp_2, CURRENT_DATE - 17, '08:00', CURRENT_DATE - 17, '12:00', 'Troca de 2 refletores LED e revisao do quadro eletrico', 480.00, 'CONCLUIDA', NOW() - INTERVAL '18 days', v_user)
    RETURNING id INTO v_man_id;

    INSERT INTO lancamentos_financeiros (tipo, categoria, descricao, origem_modulo, origem_id, fornecedor_id, valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by)
    VALUES ('DESPESA', 'MANUTENCAO_CAMPO', 'Manutencao #' || v_man_id || ' - Troca de refletores LED', 'OPERACIONAL', v_man_id, f_manut, 480.00, CURRENT_DATE - 10, CURRENT_DATE - 10, 'PAGO', 'PIX', NOW() - INTERVAL '18 days', v_user);

    INSERT INTO manutencoes (campo_id, data_inicio, hora_inicio, data_fim, hora_fim, descricao, custo, status, created_at, created_by)
    VALUES (cp_3, CURRENT_DATE + 1, '08:00', CURRENT_DATE + 1, '12:00', 'Escovacao preventiva e reposicao de borracha do gramado', 320.00, 'AGENDADA', NOW() - INTERVAL '1 day', v_user)
    RETURNING id INTO v_man_id;

    INSERT INTO lancamentos_financeiros (tipo, categoria, descricao, origem_modulo, origem_id, fornecedor_id, valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by)
    VALUES ('DESPESA', 'MANUTENCAO_CAMPO', 'Manutencao #' || v_man_id || ' - Escovacao do gramado Campo 03', 'OPERACIONAL', v_man_id, f_manut, 320.00, CURRENT_DATE + 7, NULL, 'PENDENTE', NULL, NOW() - INTERVAL '1 day', v_user);

    -- =========================================================================
    -- 10. VENDAS FINALIZADAS (10 vendas -> Baixa de Estoque + Financeiro)
    --     (Deixa Cerveja, Energetico e Meiao perto/abaixo do estoque minimo!)
    -- =========================================================================
    CREATE TEMP TABLE tmp_seed_vendas (
        seq INT,
        cliente_id INT,
        origem VARCHAR(25),
        forma_pag VARCHAR(30),
        dias_offset INT
    ) ON COMMIT DROP;

    CREATE TEMP TABLE tmp_seed_venda_itens (
        venda_seq INT,
        produto_id INT,
        qtd NUMERIC(10, 2)
    ) ON COMMIT DROP;

    INSERT INTO tmp_seed_vendas VALUES
        (1,  c_carlos,  'COMANDA_RESERVA', 'PIX',              -25),
        (2,  c_pedro,   'BAR_BALCAO',      'CARTAO_DEBITO',    -24),
        (3,  c_mariana, 'COMANDA_RESERVA', 'PIX',              -22),
        (4,  c_joao,    'BAR_BALCAO',      'DINHEIRO',         -19),
        (5,  c_thiago,  'LOJA',            'CARTAO_CREDITO',   -14),
        (6,  c_bruno,   'COMANDA_RESERVA', 'CONTA_MENSALISTA', -13),
        (7,  c_carlos,  'BAR_BALCAO',      'PIX',              -10),
        (8,  c_camila,  'BAR_BALCAO',      'CARTAO_DEBITO',     -6),
        (9,  c_diego,   'LOJA',            'CARTAO_CREDITO',    -4),
        (10, c_bruno,   'BAR_BALCAO',      'PIX',               -2);

    INSERT INTO tmp_seed_venda_itens VALUES
        (1,  p_cerveja,    12), (1,  p_agua,        6), (1,  p_espetinho, 6),
        (2,  p_cerveja,     8), (2,  p_batata,      2), (2,  p_refri,     4),
        (3,  p_gatorade,    6), (3,  p_agua,       10), (3,  p_salgado,   6),
        (4,  p_cerveja,    14), (4,  p_espetinho,   8), (4,  p_batata,    3),
        (5,  p_meiao,       4), (5,  p_luva,        2),
        (6,  p_cerveja,    10), (6,  p_energetico,  5), (6,  p_espetinho, 5),
        (7,  p_cerveja,    12), (7,  p_agua,        8), (7,  p_refri,     6),
        (8,  p_gatorade,    6), (8,  p_salgado,     8), (8,  p_batata,    2),
        (9,  p_meiao,       3), (9,  p_gatorade,    4),
        (10, p_cerveja,    12), (10, p_energetico,  5), (10, p_espetinho, 6);

    FOR rec IN SELECT * FROM tmp_seed_vendas ORDER BY seq LOOP
        v_res_venda_id := NULL;
        IF rec.origem = 'COMANDA_RESERVA' THEN
            SELECT id INTO v_res_venda_id
            FROM reservas
            WHERE cliente_id = rec.cliente_id
              AND data_reserva = CURRENT_DATE + rec.dias_offset
            LIMIT 1;
        END IF;

        INSERT INTO vendas (cliente_id, reserva_id, origem, valor_total, forma_pagamento, status, created_at, created_by)
        VALUES (rec.cliente_id, v_res_venda_id, rec.origem, 0, rec.forma_pag, 'FINALIZADA', NOW() + MAKE_INTERVAL(days => rec.dias_offset), v_user)
        RETURNING id INTO v_venda_id;

        v_venda_total := 0;

        -- Processa cada item com baixa exata no estoque
        FOR item_rec IN
            SELECT p.custo_unitario, p.preco_venda, p.estoque_atual, ti.produto_id, ti.qtd
            FROM tmp_seed_venda_itens ti
            JOIN produtos p ON p.id = ti.produto_id
            WHERE ti.venda_seq = rec.seq
        LOOP
            v_custo := item_rec.custo_unitario;
            v_preco := item_rec.preco_venda;
            v_saldo := item_rec.estoque_atual;

            INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, custo_unitario_momento, subtotal)
            VALUES (v_venda_id, item_rec.produto_id, item_rec.qtd, v_preco, v_custo, ROUND(item_rec.qtd * v_preco, 2));

            INSERT INTO movimentacoes_estoque (produto_id, tipo, quantidade, saldo_anterior, saldo_novo, referencia_modulo, referencia_id, motivo, created_at, created_by)
            VALUES (item_rec.produto_id, 'SAIDA_VENDA', item_rec.qtd, v_saldo, v_saldo - item_rec.qtd, 'VENDAS', v_venda_id, 'Venda #' || v_venda_id || ' (' || rec.origem || ')', NOW() + MAKE_INTERVAL(days => rec.dias_offset), v_user);

            UPDATE produtos SET estoque_atual = v_saldo - item_rec.qtd WHERE id = item_rec.produto_id;

            v_venda_total := v_venda_total + ROUND(item_rec.qtd * v_preco, 2);
        END LOOP;

        UPDATE vendas SET valor_total = v_venda_total WHERE id = v_venda_id;

        INSERT INTO lancamentos_financeiros (
            tipo, categoria, descricao, origem_modulo, origem_id, cliente_id,
            valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by
        )
        VALUES (
            'RECEITA',
            'VENDA_BAR_LOJA',
            'Venda #' || v_venda_id || ' (' || rec.origem || ')',
            'VENDAS',
            v_venda_id,
            rec.cliente_id,
            v_venda_total,
            CASE WHEN rec.forma_pag = 'CONTA_MENSALISTA' THEN CURRENT_DATE + 7 ELSE CURRENT_DATE + rec.dias_offset END,
            CASE WHEN rec.forma_pag = 'CONTA_MENSALISTA' THEN NULL ELSE CURRENT_DATE + rec.dias_offset END,
            CASE WHEN rec.forma_pag = 'CONTA_MENSALISTA' THEN 'PENDENTE' ELSE 'PAGO' END,
            rec.forma_pag,
            NOW() + MAKE_INTERVAL(days => rec.dias_offset),
            v_user
        );
    END LOOP;

    -- =========================================================================
    -- 11. COMANDA ABERTA HOJE (vinculada a reserva em andamento, pronta p/ demo!)
    -- =========================================================================
    INSERT INTO vendas (cliente_id, reserva_id, origem, valor_total, forma_pagamento, status, created_at, created_by)
    VALUES (c_carlos, v_res_ativa_comanda, 'COMANDA_RESERVA', 0, NULL, 'ABERTA', NOW() - INTERVAL '30 minutes', v_user)
    RETURNING id INTO v_venda_id;

    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, custo_unitario_momento, subtotal)
    SELECT v_venda_id, id, 4, preco_venda, custo_unitario, ROUND(4 * preco_venda, 2) FROM produtos WHERE id = p_agua;

    INSERT INTO venda_itens (venda_id, produto_id, quantidade, preco_unitario, custo_unitario_momento, subtotal)
    SELECT v_venda_id, id, 3, preco_venda, custo_unitario, ROUND(3 * preco_venda, 2) FROM produtos WHERE id = p_cerveja;

    UPDATE vendas
    SET valor_total = (SELECT COALESCE(SUM(subtotal), 0) FROM venda_itens WHERE venda_id = v_venda_id)
    WHERE id = v_venda_id;

    -- =========================================================================
    -- 12. DESPESAS FIXAS (4 contas: 2 pagas + 2 pendentes)
    -- =========================================================================
    INSERT INTO lancamentos_financeiros (tipo, categoria, descricao, origem_modulo, valor, data_vencimento, data_pagamento, status, forma_pagamento, created_at, created_by) VALUES
        ('DESPESA', 'DESPESA_FIXA', 'Energia Eletrica (Refletores e Bar) - Mes Anterior', 'FINANCEIRO', 1420.00, CURRENT_DATE - 15, CURRENT_DATE - 15, 'PAGO',     'BOLETO', NOW() - INTERVAL '25 days', v_user),
        ('DESPESA', 'DESPESA_FIXA', 'Internet Fibra 500Mb + Wi-Fi Clientes',              'FINANCEIRO',  149.90, CURRENT_DATE - 10, CURRENT_DATE - 10, 'PAGO',     'PIX',    NOW() - INTERVAL '20 days', v_user),
        ('DESPESA', 'DESPESA_FIXA', 'Conta de Agua e Vestiarios - Mes Atual',             'FINANCEIRO',  385.50, CURRENT_DATE + 4,  NULL,              'PENDENTE', NULL,     NOW() - INTERVAL '5 days',  v_user),
        ('DESPESA', 'DESPESA_FIXA', 'Servico de Limpeza e Conservacao - Quinzena',        'FINANCEIRO',  650.00, CURRENT_DATE + 10, NULL,              'PENDENTE', NULL,     NOW() - INTERVAL '2 days',  v_user);

END $$;

COMMIT;
