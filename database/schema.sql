-- =============================================================================
-- ERP - Complexo Desportivo (Futebol Society + Bar/Loja)
-- Script DDL idempotente para PostgreSQL (Supabase)
-- =============================================================================

-- 1. CLIENTES
CREATE TABLE IF NOT EXISTS clientes (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    cpf_cnpj VARCHAR(20) NOT NULL UNIQUE,
    telefone VARCHAR(30),
    email VARCHAR(150),
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('AVULSO', 'MENSALISTA')),
    dia_vencimento_mensalidade INT CHECK (
        dia_vencimento_mensalidade IS NULL
        OR (dia_vencimento_mensalidade BETWEEN 1 AND 28)
    ),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. FORNECEDORES
CREATE TABLE IF NOT EXISTS fornecedores (
    id SERIAL PRIMARY KEY,
    razao_social VARCHAR(150) NOT NULL,
    cnpj VARCHAR(20) NOT NULL UNIQUE,
    telefone VARCHAR(30),
    email VARCHAR(150),
    categoria_fornecimento VARCHAR(100),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. CAMPOS
CREATE TABLE IF NOT EXISTS campos (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL UNIQUE,
    tipo_gramado VARCHAR(80) NOT NULL,
    valor_hora_avulsa NUMERIC(10, 2) NOT NULL CHECK (valor_hora_avulsa >= 0),
    valor_hora_mensalista NUMERIC(10, 2) NOT NULL CHECK (valor_hora_mensalista >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'ATIVO' CHECK (status IN ('ATIVO', 'MANUTENCAO', 'INATIVO')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. PRODUTOS
CREATE TABLE IF NOT EXISTS produtos (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(150) NOT NULL UNIQUE,
    categoria VARCHAR(30) NOT NULL CHECK (categoria IN ('BEBIDA', 'SNACK', 'ARTIGO_ESPORTIVO', 'INSUMO')),
    unidade VARCHAR(15) NOT NULL DEFAULT 'UN',
    custo_unitario NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (custo_unitario >= 0),
    preco_venda NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (preco_venda >= 0),
    estoque_atual NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (estoque_atual >= 0),
    estoque_minimo NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (estoque_minimo >= 0),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. MATERIAIS DE ALUGUEL
CREATE TABLE IF NOT EXISTS materiais_aluguel (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(120) NOT NULL UNIQUE,
    quantidade_total INT NOT NULL DEFAULT 0 CHECK (quantidade_total >= 0),
    valor_aluguel NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (valor_aluguel >= 0),
    ativo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 6. COMPRAS
CREATE TABLE IF NOT EXISTS compras (
    id SERIAL PRIMARY KEY,
    fornecedor_id INT NOT NULL REFERENCES fornecedores(id),
    data_compra DATE NOT NULL DEFAULT CURRENT_DATE,
    data_vencimento_pagamento DATE NOT NULL,
    valor_total NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE' CHECK (status IN ('PENDENTE', 'RECEBIDA', 'CANCELADA')),
    observacao TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL
);

-- 7. ITENS DE COMPRA
CREATE TABLE IF NOT EXISTS compra_itens (
    id SERIAL PRIMARY KEY,
    compra_id INT NOT NULL REFERENCES compras(id) ON DELETE CASCADE,
    produto_id INT NOT NULL REFERENCES produtos(id),
    quantidade NUMERIC(10, 2) NOT NULL CHECK (quantidade > 0),
    custo_unitario NUMERIC(10, 2) NOT NULL CHECK (custo_unitario >= 0),
    subtotal NUMERIC(12, 2) NOT NULL CHECK (subtotal >= 0)
);

-- 8. MOVIMENTACOES DE ESTOQUE (append-only / imutavel)
CREATE TABLE IF NOT EXISTS movimentacoes_estoque (
    id BIGSERIAL PRIMARY KEY,
    produto_id INT NOT NULL REFERENCES produtos(id),
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('ENTRADA_COMPRA', 'SAIDA_VENDA', 'AJUSTE_ENTRADA', 'AJUSTE_SAIDA')),
    quantidade NUMERIC(10, 2) NOT NULL CHECK (quantidade > 0),
    saldo_anterior NUMERIC(10, 2) NOT NULL CHECK (saldo_anterior >= 0),
    saldo_novo NUMERIC(10, 2) NOT NULL CHECK (saldo_novo >= 0),
    referencia_modulo VARCHAR(20) NOT NULL CHECK (referencia_modulo IN ('COMPRAS', 'VENDAS', 'ESTOQUE')),
    referencia_id INT,
    motivo TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL
);

-- 9. RESERVAS
CREATE TABLE IF NOT EXISTS reservas (
    id SERIAL PRIMARY KEY,
    campo_id INT NOT NULL REFERENCES campos(id),
    cliente_id INT NOT NULL REFERENCES clientes(id),
    data_reserva DATE NOT NULL,
    hora_inicio TIME NOT NULL,
    hora_fim TIME NOT NULL,
    tipo_reserva VARCHAR(20) NOT NULL CHECK (tipo_reserva IN ('AVULSA', 'MENSALISTA')),
    valor_campo NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (valor_campo >= 0),
    valor_materiais NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (valor_materiais >= 0),
    valor_total NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'AGENDADA' CHECK (status IN ('AGENDADA', 'EM_ANDAMENTO', 'CONCLUIDA', 'CANCELADA', 'NO_SHOW')),
    observacao TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL,
    CONSTRAINT chk_reservas_hora_fim_maior CHECK (hora_fim > hora_inicio)
);

-- 10. HISTORICO DE STATUS DE RESERVA (append-only / imutavel)
CREATE TABLE IF NOT EXISTS reserva_historico_status (
    id BIGSERIAL PRIMARY KEY,
    reserva_id INT NOT NULL REFERENCES reservas(id) ON DELETE CASCADE,
    status_anterior VARCHAR(30),
    status_novo VARCHAR(30) NOT NULL,
    observacao TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL
);

-- 11. MATERIAIS VINCULADOS A RESERVA
CREATE TABLE IF NOT EXISTS reserva_materiais (
    id SERIAL PRIMARY KEY,
    reserva_id INT NOT NULL REFERENCES reservas(id) ON DELETE CASCADE,
    material_id INT NOT NULL REFERENCES materiais_aluguel(id),
    quantidade INT NOT NULL CHECK (quantidade > 0),
    valor_unitario NUMERIC(10, 2) NOT NULL CHECK (valor_unitario >= 0)
);

-- 12. MANUTENCOES DE CAMPOS
CREATE TABLE IF NOT EXISTS manutencoes (
    id SERIAL PRIMARY KEY,
    campo_id INT NOT NULL REFERENCES campos(id),
    data_inicio DATE NOT NULL,
    hora_inicio TIME NOT NULL,
    data_fim DATE NOT NULL,
    hora_fim TIME NOT NULL,
    descricao TEXT NOT NULL,
    custo NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (custo >= 0),
    status VARCHAR(20) NOT NULL DEFAULT 'AGENDADA' CHECK (status IN ('AGENDADA', 'EM_EXECUCAO', 'CONCLUIDA', 'CANCELADA')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL,
    CONSTRAINT chk_manutencoes_periodo CHECK (
        data_fim > data_inicio OR (data_fim = data_inicio AND hora_fim > hora_inicio)
    )
);

-- 13. VENDAS / COMANDAS
CREATE TABLE IF NOT EXISTS vendas (
    id SERIAL PRIMARY KEY,
    cliente_id INT REFERENCES clientes(id),
    reserva_id INT REFERENCES reservas(id),
    origem VARCHAR(25) NOT NULL CHECK (origem IN ('BAR_BALCAO', 'COMANDA_RESERVA', 'LOJA')),
    valor_total NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (valor_total >= 0),
    forma_pagamento VARCHAR(30) CHECK (
        forma_pagamento IS NULL
        OR forma_pagamento IN ('PIX', 'CARTAO_CREDITO', 'CARTAO_DEBITO', 'DINHEIRO', 'CONTA_MENSALISTA')
    ),
    status VARCHAR(20) NOT NULL DEFAULT 'ABERTA' CHECK (status IN ('ABERTA', 'FINALIZADA', 'CANCELADA')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL
);

-- 14. ITENS DE VENDA
CREATE TABLE IF NOT EXISTS venda_itens (
    id SERIAL PRIMARY KEY,
    venda_id INT NOT NULL REFERENCES vendas(id) ON DELETE CASCADE,
    produto_id INT NOT NULL REFERENCES produtos(id),
    quantidade NUMERIC(10, 2) NOT NULL CHECK (quantidade > 0),
    preco_unitario NUMERIC(10, 2) NOT NULL CHECK (preco_unitario >= 0),
    custo_unitario_momento NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (custo_unitario_momento >= 0),
    subtotal NUMERIC(12, 2) NOT NULL CHECK (subtotal >= 0)
);

-- 15. LANCAMENTOS FINANCEIROS
CREATE TABLE IF NOT EXISTS lancamentos_financeiros (
    id BIGSERIAL PRIMARY KEY,
    tipo VARCHAR(15) NOT NULL CHECK (tipo IN ('RECEITA', 'DESPESA')),
    categoria VARCHAR(30) NOT NULL CHECK (
        categoria IN (
            'RESERVA_CAMPO',
            'MENSALIDADE',
            'VENDA_BAR_LOJA',
            'ALUGUEL_MATERIAL',
            'COMPRA_ESTOQUE',
            'MANUTENCAO_CAMPO',
            'DESPESA_FIXA'
        )
    ),
    descricao TEXT NOT NULL,
    origem_modulo VARCHAR(20) NOT NULL CHECK (origem_modulo IN ('COMPRAS', 'VENDAS', 'OPERACIONAL', 'FINANCEIRO')),
    origem_id INT,
    cliente_id INT REFERENCES clientes(id),
    fornecedor_id INT REFERENCES fornecedores(id),
    valor NUMERIC(12, 2) NOT NULL CHECK (valor > 0),
    data_vencimento DATE NOT NULL,
    data_pagamento DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDENTE' CHECK (status IN ('PENDENTE', 'PAGO', 'ATRASADO', 'CANCELADO')),
    forma_pagamento VARCHAR(30),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by VARCHAR(255) NOT NULL
);

-- =============================================================================
-- INDICES PARA PERFORMANCE OPERACIONAL E HISTORICA
-- =============================================================================
CREATE INDEX IF NOT EXISTS idx_clientes_ativo ON clientes(ativo);
CREATE INDEX IF NOT EXISTS idx_fornecedores_ativo ON fornecedores(ativo);
CREATE INDEX IF NOT EXISTS idx_produtos_categoria_ativo ON produtos(categoria, ativo);

CREATE INDEX IF NOT EXISTS idx_compras_fornecedor ON compras(fornecedor_id);
CREATE INDEX IF NOT EXISTS idx_compras_data_status ON compras(data_compra, status);
CREATE INDEX IF NOT EXISTS idx_compra_itens_compra ON compra_itens(compra_id);
CREATE INDEX IF NOT EXISTS idx_compra_itens_produto ON compra_itens(produto_id);

CREATE INDEX IF NOT EXISTS idx_mov_estoque_produto ON movimentacoes_estoque(produto_id);
CREATE INDEX IF NOT EXISTS idx_mov_estoque_created_at ON movimentacoes_estoque(created_at);
CREATE INDEX IF NOT EXISTS idx_mov_estoque_tipo ON movimentacoes_estoque(tipo);

CREATE INDEX IF NOT EXISTS idx_reservas_campo_data ON reservas(campo_id, data_reserva);
CREATE INDEX IF NOT EXISTS idx_reservas_cliente ON reservas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_reservas_status_data ON reservas(status, data_reserva);
CREATE INDEX IF NOT EXISTS idx_reserva_hist_reserva ON reserva_historico_status(reserva_id);
CREATE INDEX IF NOT EXISTS idx_reserva_mat_reserva ON reserva_materiais(reserva_id);
CREATE INDEX IF NOT EXISTS idx_reserva_mat_material ON reserva_materiais(material_id);

CREATE INDEX IF NOT EXISTS idx_manutencoes_campo_datas ON manutencoes(campo_id, data_inicio, data_fim);
CREATE INDEX IF NOT EXISTS idx_manutencoes_status ON manutencoes(status);

CREATE INDEX IF NOT EXISTS idx_vendas_cliente ON vendas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_vendas_reserva ON vendas(reserva_id);
CREATE INDEX IF NOT EXISTS idx_vendas_status_created ON vendas(status, created_at);
CREATE INDEX IF NOT EXISTS idx_venda_itens_venda ON venda_itens(venda_id);
CREATE INDEX IF NOT EXISTS idx_venda_itens_produto ON venda_itens(produto_id);

CREATE INDEX IF NOT EXISTS idx_fin_tipo_status_venc ON lancamentos_financeiros(tipo, status, data_vencimento);
CREATE INDEX IF NOT EXISTS idx_fin_cliente_status ON lancamentos_financeiros(cliente_id, status);
CREATE INDEX IF NOT EXISTS idx_fin_fornecedor_status ON lancamentos_financeiros(fornecedor_id, status);
CREATE INDEX IF NOT EXISTS idx_fin_data_pagamento ON lancamentos_financeiros(data_pagamento);
CREATE INDEX IF NOT EXISTS idx_fin_origem ON lancamentos_financeiros(origem_modulo, origem_id);
