"""Modulo 01 - Cadastros Base (Clientes, Fornecedores, Campos, Produtos e Materiais)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from services import cadastro_service
from ui.components import (
    format_brl,
    handle_exception,
    render_page_header,
    set_flash_message,
    show_flash_message,
)

render_page_header(
    "🗂️ Cadastros Base",
    "Gestao de Clientes, Fornecedores, Campos, Produtos e Materiais de Aluguel. "
    "Registros nunca sao excluidos fisicamente (inativacao logica para preservar o historico).",
)
show_flash_message()

tab_cli, tab_forn, tab_camp, tab_prod, tab_mat = st.tabs(
    ["👥 Clientes", "🏭 Fornecedores", "🏟️ Campos", "🥤 Produtos", "⚽ Materiais de Aluguel"]
)

# ---------------------------------------------------------------------------
# ABA 1: CLIENTES
# ---------------------------------------------------------------------------
with tab_cli:
    try:
        clientes = cadastro_service.listar_clientes(somente_ativos=False)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar clientes")
        clientes = []

    col_form, col_list = st.columns([1, 2], gap="large")
    with col_form:
        st.subheader("Novo Cliente")
        with st.form("form_novo_cliente", clear_on_submit=True):
            nome = st.text_input("Nome Completo *")
            cpf_cnpj = st.text_input("CPF / CNPJ *", placeholder="000.000.000-00 ou 00.000.000/0000-00")
            telefone = st.text_input("Telefone / WhatsApp", placeholder="(87) 99999-0000")
            email = st.text_input("E-mail", placeholder="cliente@email.com")
            tipo = st.selectbox("Tipo *", ["AVULSO", "MENSALISTA"])
            dia_venc = st.number_input(
                "Dia Vencimento Mensalidade (1-28)",
                min_value=1,
                max_value=28,
                value=10,
                help="Obrigatorio apenas para clientes MENSALISTAS.",
            )
            if st.form_submit_button("Cadastrar Cliente", type="primary", use_container_width=True):
                try:
                    cid = cadastro_service.criar_cliente(
                        nome=nome,
                        cpf_cnpj=cpf_cnpj,
                        telefone=telefone,
                        email=email,
                        tipo=tipo,
                        dia_vencimento_mensalidade=int(dia_venc) if tipo == "MENSALISTA" else None,
                    )
                    set_flash_message(f"Cliente #{cid} cadastrado com sucesso!")
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Erro ao cadastrar cliente")

    with col_list:
        st.subheader(f"Clientes Cadastrados ({len(clientes)})")
        if clientes:
            busca_cli = st.text_input("Buscar cliente por nome ou CPF/CNPJ", key="busca_cli")
            clientes_filtrados = [
                c for c in clientes
                if not busca_cli.strip()
                or busca_cli.strip().lower() in c["nome"].lower()
                or busca_cli.strip().lower() in c["cpf_cnpj"].lower()
            ]
            df = pd.DataFrame(clientes_filtrados)[
                ["id", "nome", "cpf_cnpj", "telefone", "tipo", "dia_vencimento_mensalidade", "ativo"]
            ] if clientes_filtrados else pd.DataFrame()
            if not df.empty:
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("Nenhum cliente corresponde a busca.")

            with st.expander("Editar ou Ativar/Inativar Cliente"):
                opcoes = {f"#{c['id']} - {c['nome']} ({'Ativo' if c['ativo'] else 'Inativo'})": c for c in clientes}
                sel_label = st.selectbox("Selecione o cliente", list(opcoes.keys()), key="sel_edit_cli")
                sel = opcoes[sel_label]
                with st.form(f"form_edit_cliente_{sel['id']}"):
                    e_nome = st.text_input("Nome *", value=sel["nome"])
                    e_doc = st.text_input("CPF/CNPJ *", value=sel["cpf_cnpj"])
                    e_tel = st.text_input("Telefone", value=sel["telefone"] or "")
                    e_email = st.text_input("E-mail", value=sel["email"] or "")
                    e_tipo = st.selectbox("Tipo", ["AVULSO", "MENSALISTA"], index=0 if sel["tipo"] == "AVULSO" else 1)
                    e_dia = st.number_input(
                        "Dia Vencimento (1-28)",
                        min_value=1,
                        max_value=28,
                        value=int(sel["dia_vencimento_mensalidade"] or 10),
                    )
                    e_ativo = st.checkbox("Cadastro Ativo", value=bool(sel["ativo"]))
                    if st.form_submit_button("Salvar Alteracoes", type="primary"):
                        try:
                            cadastro_service.atualizar_cliente(
                                cliente_id=int(sel["id"]),
                                nome=e_nome,
                                cpf_cnpj=e_doc,
                                telefone=e_tel,
                                email=e_email,
                                tipo=e_tipo,
                                dia_vencimento_mensalidade=int(e_dia) if e_tipo == "MENSALISTA" else None,
                                ativo=e_ativo,
                            )
                            set_flash_message(f"Cliente #{sel['id']} atualizado com sucesso!")
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao atualizar cliente")
        else:
            st.info("Nenhum cliente cadastrado ainda.")

# ---------------------------------------------------------------------------
# ABA 2: FORNECEDORES
# ---------------------------------------------------------------------------
with tab_forn:
    try:
        fornecedores = cadastro_service.listar_fornecedores(somente_ativos=False)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar fornecedores")
        fornecedores = []

    col_form, col_list = st.columns([1, 2], gap="large")
    with col_form:
        st.subheader("Novo Fornecedor")
        with st.form("form_novo_fornecedor", clear_on_submit=True):
            razao = st.text_input("Razao Social *")
            cnpj = st.text_input("CNPJ *", placeholder="00.000.000/0000-00")
            tel = st.text_input("Telefone", placeholder="(87) 3761-0000")
            email = st.text_input("E-mail", placeholder="contato@fornecedor.com.br")
            cat = st.text_input("Categoria de Fornecimento", placeholder="Ex: Bebidas, Snacks, Materiais")
            if st.form_submit_button("Cadastrar Fornecedor", type="primary", use_container_width=True):
                try:
                    fid = cadastro_service.criar_fornecedor(razao, cnpj, tel, email, cat)
                    set_flash_message(f"Fornecedor #{fid} cadastrado com sucesso!")
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Erro ao cadastrar fornecedor")

    with col_list:
        st.subheader(f"Fornecedores Cadastrados ({len(fornecedores)})")
        if fornecedores:
            df = pd.DataFrame(fornecedores)[
                ["id", "razao_social", "cnpj", "telefone", "categoria_fornecimento", "ativo"]
            ]
            st.dataframe(df, use_container_width=True, hide_index=True)

            with st.expander("Editar ou Ativar/Inativar Fornecedor"):
                opcoes = {
                    f"#{f['id']} - {f['razao_social']} ({'Ativo' if f['ativo'] else 'Inativo'})": f
                    for f in fornecedores
                }
                sel = opcoes[st.selectbox("Selecione o fornecedor", list(opcoes.keys()), key="sel_edit_forn")]
                with st.form(f"form_edit_forn_{sel['id']}"):
                    e_razao = st.text_input("Razao Social *", value=sel["razao_social"])
                    e_cnpj = st.text_input("CNPJ *", value=sel["cnpj"])
                    e_tel = st.text_input("Telefone", value=sel["telefone"] or "")
                    e_email = st.text_input("E-mail", value=sel["email"] or "")
                    e_cat = st.text_input("Categoria", value=sel["categoria_fornecimento"] or "")
                    e_ativo = st.checkbox("Cadastro Ativo", value=bool(sel["ativo"]))
                    if st.form_submit_button("Salvar Alteracoes", type="primary"):
                        try:
                            cadastro_service.atualizar_fornecedor(
                                int(sel["id"]), e_razao, e_cnpj, e_tel, e_email, e_cat, e_ativo
                            )
                            set_flash_message(f"Fornecedor #{sel['id']} atualizado com sucesso!")
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao atualizar fornecedor")
        else:
            st.info("Nenhum fornecedor cadastrado ainda.")

# ---------------------------------------------------------------------------
# ABA 3: CAMPOS
# ---------------------------------------------------------------------------
with tab_camp:
    try:
        campos = cadastro_service.listar_campos(somente_ativos=False)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar campos")
        campos = []

    col_form, col_list = st.columns([1, 2], gap="large")
    with col_form:
        st.subheader("Novo Campo")
        with st.form("form_novo_campo", clear_on_submit=True):
            nome = st.text_input("Nome do Campo *", placeholder="Ex: Campo Society 01")
            gramado = st.text_input("Tipo de Gramado *", value="Sintetico FIFA Pro")
            val_avulsa = st.number_input("Valor Hora Avulsa (R$) *", min_value=0.0, value=180.0, step=10.0)
            val_mens = st.number_input("Valor Hora Mensalista (R$) *", min_value=0.0, value=150.0, step=10.0)
            status = st.selectbox("Status Inicial", ["ATIVO", "MANUTENCAO", "INATIVO"])
            if st.form_submit_button("Cadastrar Campo", type="primary", use_container_width=True):
                try:
                    cid = cadastro_service.criar_campo(nome, gramado, val_avulsa, val_mens, status)
                    set_flash_message(f"Campo #{cid} cadastrado com sucesso!")
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Erro ao cadastrar campo")

    with col_list:
        st.subheader(f"Campos Cadastrados ({len(campos)})")
        if campos:
            df = pd.DataFrame(campos)[
                ["id", "nome", "tipo_gramado", "valor_hora_avulsa", "valor_hora_mensalista", "status"]
            ]
            df["valor_hora_avulsa"] = df["valor_hora_avulsa"].apply(format_brl)
            df["valor_hora_mensalista"] = df["valor_hora_mensalista"].apply(format_brl)
            st.dataframe(df, use_container_width=True, hide_index=True)

            with st.expander("Editar ou Alterar Status do Campo"):
                opcoes = {f"#{c['id']} - {c['nome']} ({c['status']})": c for c in campos}
                sel = opcoes[st.selectbox("Selecione o campo", list(opcoes.keys()), key="sel_edit_campo")]
                status_opts = ["ATIVO", "MANUTENCAO", "INATIVO"]
                with st.form(f"form_edit_campo_{sel['id']}"):
                    e_nome = st.text_input("Nome *", value=sel["nome"])
                    e_gram = st.text_input("Tipo de Gramado *", value=sel["tipo_gramado"])
                    e_av = st.number_input("Valor Hora Avulsa (R$)", min_value=0.0, value=float(sel["valor_hora_avulsa"]), step=10.0)
                    e_mn = st.number_input("Valor Hora Mensalista (R$)", min_value=0.0, value=float(sel["valor_hora_mensalista"]), step=10.0)
                    e_st = st.selectbox("Status", status_opts, index=status_opts.index(sel["status"]))
                    if st.form_submit_button("Salvar Alteracoes", type="primary"):
                        try:
                            cadastro_service.atualizar_campo(int(sel["id"]), e_nome, e_gram, e_av, e_mn, e_st)
                            set_flash_message(f"Campo #{sel['id']} atualizado com sucesso!")
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao atualizar campo")
        else:
            st.info("Nenhum campo cadastrado ainda.")

# ---------------------------------------------------------------------------
# ABA 4: PRODUTOS
# ---------------------------------------------------------------------------
with tab_prod:
    try:
        produtos = cadastro_service.listar_produtos(somente_ativos=False)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar produtos")
        produtos = []

    col_form, col_list = st.columns([1, 2], gap="large")
    with col_form:
        st.subheader("Novo Produto (Bar/Loja)")
        with st.form("form_novo_produto", clear_on_submit=True):
            nome = st.text_input("Nome do Produto *", placeholder="Ex: Agua Mineral 500ml")
            categoria = st.selectbox("Categoria *", ["BEBIDA", "SNACK", "ARTIGO_ESPORTIVO", "INSUMO"])
            unidade = st.text_input("Unidade *", value="UN", placeholder="UN, CX, L, KG")
            custo = st.number_input("Custo Unitario Inicial (R$)", min_value=0.0, value=2.50, step=0.50)
            preco = st.number_input("Preco de Venda (R$)", min_value=0.0, value=5.00, step=0.50)
            est_min = st.number_input("Estoque Minimo", min_value=0.0, value=10.0, step=1.0)
            if st.form_submit_button("Cadastrar Produto", type="primary", use_container_width=True):
                try:
                    pid = cadastro_service.criar_produto(nome, categoria, unidade, custo, preco, est_min)
                    set_flash_message(f"Produto #{pid} cadastrado! Alimente o estoque via Compras ou Ajuste Manual.")
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Erro ao cadastrar produto")

    with col_list:
        st.subheader(f"Produtos Cadastrados ({len(produtos)})")
        if produtos:
            busca_prod = st.text_input("Buscar produto por nome ou categoria", key="busca_prod")
            produtos_filtrados = [
                p for p in produtos
                if not busca_prod.strip()
                or busca_prod.strip().lower() in p["nome"].lower()
                or busca_prod.strip().lower() in p["categoria"].lower()
            ]
            if produtos_filtrados:
                df = pd.DataFrame(produtos_filtrados)[
                    ["id", "nome", "categoria", "unidade", "custo_unitario", "preco_venda", "estoque_atual", "estoque_minimo", "ativo"]
                ]
                df["custo_unitario"] = df["custo_unitario"].apply(format_brl)
                df["preco_venda"] = df["preco_venda"].apply(format_brl)
                st.dataframe(df, use_container_width=True, hide_index=True)
            else:
                st.info("Nenhum produto corresponde a busca.")

            with st.expander("Editar ou Ativar/Inativar Produto"):
                opcoes = {f"#{p['id']} - {p['nome']} ({'Ativo' if p['ativo'] else 'Inativo'})": p for p in produtos}
                sel = opcoes[st.selectbox("Selecione o produto", list(opcoes.keys()), key="sel_edit_prod")]
                cat_opts = ["BEBIDA", "SNACK", "ARTIGO_ESPORTIVO", "INSUMO"]
                with st.form(f"form_edit_prod_{sel['id']}"):
                    e_nome = st.text_input("Nome *", value=sel["nome"])
                    e_cat = st.selectbox("Categoria", cat_opts, index=cat_opts.index(sel["categoria"]))
                    e_un = st.text_input("Unidade", value=sel["unidade"])
                    e_custo = st.number_input("Custo Unitario (R$)", min_value=0.0, value=float(sel["custo_unitario"]), step=0.50)
                    e_preco = st.number_input("Preco de Venda (R$)", min_value=0.0, value=float(sel["preco_venda"]), step=0.50)
                    e_min = st.number_input("Estoque Minimo", min_value=0.0, value=float(sel["estoque_minimo"]), step=1.0)
                    e_ativo = st.checkbox("Produto Ativo", value=bool(sel["ativo"]))
                    if st.form_submit_button("Salvar Alteracoes", type="primary"):
                        try:
                            cadastro_service.atualizar_produto(
                                int(sel["id"]), e_nome, e_cat, e_un, e_custo, e_preco, e_min, e_ativo
                            )
                            set_flash_message(f"Produto #{sel['id']} atualizado com sucesso!")
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao atualizar produto")
        else:
            st.info("Nenhum produto cadastrado ainda.")

# ---------------------------------------------------------------------------
# ABA 5: MATERIAIS DE ALUGUEL
# ---------------------------------------------------------------------------
with tab_mat:
    try:
        materiais = cadastro_service.listar_materiais(somente_ativos=False)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar materiais")
        materiais = []

    col_form, col_list = st.columns([1, 2], gap="large")
    with col_form:
        st.subheader("Novo Material de Aluguel")
        with st.form("form_novo_material", clear_on_submit=True):
            nome = st.text_input("Nome do Material *", placeholder="Ex: Bola Society Oficial, Kit Coletes")
            qtd = st.number_input("Quantidade Total Disponivel *", min_value=0, value=10, step=1)
            valor = st.number_input("Valor do Aluguel (R$) *", min_value=0.0, value=15.0, step=1.0)
            if st.form_submit_button("Cadastrar Material", type="primary", use_container_width=True):
                try:
                    mid = cadastro_service.criar_material(nome, int(qtd), valor)
                    set_flash_message(f"Material #{mid} cadastrado com sucesso!")
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Erro ao cadastrar material")

    with col_list:
        st.subheader(f"Materiais Cadastrados ({len(materiais)})")
        if materiais:
            df = pd.DataFrame(materiais)[["id", "nome", "quantidade_total", "valor_aluguel", "ativo"]]
            df["valor_aluguel"] = df["valor_aluguel"].apply(format_brl)
            st.dataframe(df, use_container_width=True, hide_index=True)

            with st.expander("Editar ou Ativar/Inativar Material"):
                opcoes = {f"#{m['id']} - {m['nome']} ({'Ativo' if m['ativo'] else 'Inativo'})": m for m in materiais}
                sel = opcoes[st.selectbox("Selecione o material", list(opcoes.keys()), key="sel_edit_mat")]
                with st.form(f"form_edit_mat_{sel['id']}"):
                    e_nome = st.text_input("Nome *", value=sel["nome"])
                    e_qtd = st.number_input("Quantidade Total", min_value=0, value=int(sel["quantidade_total"]), step=1)
                    e_val = st.number_input("Valor Aluguel (R$)", min_value=0.0, value=float(sel["valor_aluguel"]), step=1.0)
                    e_ativo = st.checkbox("Material Ativo", value=bool(sel["ativo"]))
                    if st.form_submit_button("Salvar Alteracoes", type="primary"):
                        try:
                            cadastro_service.atualizar_material(int(sel["id"]), e_nome, int(e_qtd), e_val, e_ativo)
                            set_flash_message(f"Material #{sel['id']} atualizado com sucesso!")
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao atualizar material")
        else:
            st.info("Nenhum material de aluguel cadastrado ainda.")
