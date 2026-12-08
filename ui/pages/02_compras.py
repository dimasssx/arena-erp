"""Modulo 02 - Compras (Pedidos e Confirmacao de Recebimento -> Estoque + Financeiro)."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from services import cadastro_service, compras_service
from ui.components import (
    format_brl,
    format_date_br,
    get_current_user_email,
    handle_exception,
    render_page_header,
    render_status_badge,
    set_flash_message,
    show_flash_message,
)

render_page_header(
    "🛒 Compras & Suprimentos",
    "Crie pedidos de compra e confirme o recebimento para dar entrada automatica no Estoque "
    "e lancar a conta a pagar no Financeiro em transacao atomica.",
)
show_flash_message()

if "compra_carrinho" not in st.session_state:
    st.session_state["compra_carrinho"] = []

tab_novo, tab_pedidos = st.tabs(["➕ Novo Pedido de Compra", "📋 Pedidos & Recebimento"])

# ---------------------------------------------------------------------------
# ABA 1: NOVO PEDIDO DE COMPRA
# ---------------------------------------------------------------------------
with tab_novo:
    try:
        fornecedores = cadastro_service.listar_fornecedores(somente_ativos=True)
        produtos = cadastro_service.listar_produtos(somente_ativos=True)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar cadastros")
        fornecedores, produtos = [], []

    if not fornecedores or not produtos:
        st.info("Cadastre pelo menos um **Fornecedor ativo** e um **Produto ativo** em Cadastros Base antes de criar compras.")
    else:
        col_add, col_cart = st.columns([1, 1.3], gap="large")

        with col_add:
            st.subheader("1. Adicionar Itens ao Pedido")
            prod_map = {f"#{p['id']} - {p['nome']} ({p['unidade']})": p for p in produtos}
            sel_prod_label = st.selectbox("Produto", list(prod_map.keys()))
            sel_prod = prod_map[sel_prod_label]

            c1, c2 = st.columns(2)
            with c1:
                qtd = st.number_input("Quantidade", min_value=0.01, value=10.0, step=1.0, key="compra_qtd_input")
            with c2:
                custo = st.number_input(
                    "Custo Unitario (R$)",
                    min_value=0.0,
                    value=float(sel_prod["custo_unitario"]),
                    step=0.50,
                    key=f"compra_custo_{sel_prod['id']}",
                )

            if st.button("Adicionar Item", use_container_width=True):
                st.session_state["compra_carrinho"].append(
                    {
                        "produto_id": int(sel_prod["id"]),
                        "produto_nome": sel_prod["nome"],
                        "unidade": sel_prod["unidade"],
                        "quantidade": float(qtd),
                        "custo_unitario": float(custo),
                        "subtotal": round(float(qtd) * float(custo), 2),
                    }
                )
                st.rerun()

        with col_cart:
            st.subheader("2. Itens do Pedido")
            carrinho = st.session_state["compra_carrinho"]
            if carrinho:
                for idx, item in enumerate(carrinho):
                    rc1, rc2, rc3, rc4 = st.columns([2.4, 1.1, 1.2, 0.7])
                    rc1.write(f"**{item['produto_nome']}**")
                    rc2.write(f"{item['quantidade']:.2f} {item['unidade']}")
                    rc3.write(format_brl(item["subtotal"]))
                    if rc4.button("🗑️", key=f"rm_cart_{idx}", help="Remover item"):
                        st.session_state["compra_carrinho"].pop(idx)
                        st.rerun()

                total_pedido = sum(i["subtotal"] for i in carrinho)
                st.markdown(f"**Total do Pedido:** {format_brl(total_pedido)}")

                if st.button("🗑️ Limpar Todos os Itens"):
                    st.session_state["compra_carrinho"] = []
                    st.rerun()

                st.divider()
                st.subheader("3. Dados do Fornecedor e Vencimento")
                with st.form("form_finalizar_pedido_compra"):
                    forn_map = {f"#{f['id']} - {f['razao_social']}": f["id"] for f in fornecedores}
                    sel_forn = st.selectbox("Fornecedor *", list(forn_map.keys()))
                    d1, d2 = st.columns(2)
                    with d1:
                        data_compra = st.date_input("Data da Compra", value=date.today())
                    with d2:
                        data_venc = st.date_input("Vencimento do Pagamento", value=date.today() + timedelta(days=15))
                    obs = st.text_area("Observacao", placeholder="NF, condicoes de entrega, etc.")

                    if st.form_submit_button("Salvar Pedido (PENDENTE)", type="primary", use_container_width=True):
                        try:
                            compra_id = compras_service.criar_pedido_compra(
                                fornecedor_id=int(forn_map[sel_forn]),
                                data_compra=data_compra,
                                data_vencimento_pagamento=data_venc,
                                itens=carrinho,
                                observacao=obs,
                                created_by=get_current_user_email(),
                            )
                            st.session_state["compra_carrinho"] = []
                            set_flash_message(
                                f"Pedido de Compra #{compra_id} criado com status PENDENTE! "
                                "Confirme o recebimento na aba 'Pedidos & Recebimento' quando a mercadoria chegar."
                            )
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao criar pedido de compra")
            else:
                st.info("Nenhum item adicionado ainda.")

# ---------------------------------------------------------------------------
# ABA 2: PEDIDOS E RECEBIMENTO
# ---------------------------------------------------------------------------
with tab_pedidos:
    filtro_status = st.selectbox("Filtrar por status", ["TODOS", "PENDENTE", "RECEBIDA", "CANCELADA"])
    try:
        compras = compras_service.listar_compras(status=filtro_status)
    except Exception as exc:
        handle_exception(exc, "Erro ao listar compras")
        compras = []

    if not compras:
        st.info("Nenhum pedido de compra encontrado para o filtro selecionado.")
    else:
        for compra in compras:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([1.4, 1.8, 1.2, 1.5])
                with c1:
                    st.markdown(f"**Compra #{compra['id']}**")
                    st.markdown(render_status_badge(compra["status"]), unsafe_allow_html=True)
                with c2:
                    st.write(f"**Fornecedor:** {compra['fornecedor_nome']}")
                    st.caption(
                        f"Compra: {format_date_br(compra['data_compra'])} | "
                        f"Vencimento: {format_date_br(compra['data_vencimento_pagamento'])}"
                    )
                with c3:
                    st.metric("Valor Total", format_brl(compra["valor_total"]))
                with c4:
                    if compra["status"] == "PENDENTE":
                        if st.button(
                            "✅ Confirmar Recebimento",
                            key=f"rec_compra_{compra['id']}",
                            type="primary",
                            use_container_width=True,
                        ):
                            try:
                                res = compras_service.confirmar_recebimento_compra(
                                    int(compra["id"]), get_current_user_email()
                                )
                                set_flash_message(
                                    f"Compra #{res['compra_id']} RECEBIDA! {res['itens_processados']} item(ns) "
                                    f"deram entrada no estoque e a despesa #{res['lancamento_financeiro_id']} "
                                    f"({format_brl(res['valor_total'])}) foi lancada no Financeiro."
                                )
                                st.rerun()
                            except Exception as exc:
                                handle_exception(exc, "Erro ao confirmar recebimento")

                        if st.button(
                            "Cancelar Pedido",
                            key=f"canc_compra_{compra['id']}",
                            use_container_width=True,
                        ):
                            try:
                                compras_service.cancelar_pedido_compra(int(compra["id"]))
                                set_flash_message(f"Compra #{compra['id']} cancelada.")
                                st.rerun()
                            except Exception as exc:
                                handle_exception(exc, "Erro ao cancelar pedido")
                    else:
                        st.caption(f"Criado por: {compra['created_by']}")

                with st.expander("Ver Itens do Pedido"):
                    itens = compras_service.listar_itens_compra(int(compra["id"]))
                    if itens:
                        df_it = pd.DataFrame(itens)[["produto_nome", "unidade", "quantidade", "custo_unitario", "subtotal"]]
                        df_it["custo_unitario"] = df_it["custo_unitario"].apply(format_brl)
                        df_it["subtotal"] = df_it["subtotal"].apply(format_brl)
                        st.dataframe(df_it, use_container_width=True, hide_index=True)
                    if compra.get("observacao"):
                        st.caption(f"Obs.: {compra['observacao']}")
