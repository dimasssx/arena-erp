"""Modulo 03 - Estoque (Inventario Atual, Alertas de Ruptura, Extrato Imutavel e Ajuste Manual)."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from services import cadastro_service, estoque_service
from ui.components import (
    format_brl,
    get_current_user_email,
    handle_exception,
    render_page_header,
    set_flash_message,
    show_flash_message,
)

render_page_header(
    "📦 Controle de Estoque",
    "Inventario em tempo real, alertas de estoque minimo, historico imutavel (append-only) e ajustes manuais.",
)
show_flash_message()

tab_inv, tab_ext, tab_aj = st.tabs(
    ["📊 Inventario Atual", "📜 Extrato de Movimentacoes", "🔧 Ajuste Manual"]
)

# ---------------------------------------------------------------------------
# ABA 1: INVENTARIO ATUAL
# ---------------------------------------------------------------------------
with tab_inv:
    try:
        inventario = estoque_service.listar_inventario(somente_ativos=True)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar inventario")
        inventario = []

    if not inventario:
        st.info("Nenhum produto ativo cadastrado.")
    else:
        qtd_alerta = sum(1 for p in inventario if p["alerta_ruptura"])
        valor_total_est = sum(float(p["valor_estoque_custo"]) for p in inventario)

        k1, k2, k3 = st.columns(3)
        k1.metric("Produtos Ativos", len(inventario))
        k2.metric("Alertas de Estoque Minimo", qtd_alerta, delta="Repor" if qtd_alerta > 0 else "OK", delta_color="inverse")
        k3.metric("Valor Total em Estoque (Custo)", format_brl(valor_total_est))

        if qtd_alerta > 0:
            st.warning(f"⚠️ Existem **{qtd_alerta} produto(s)** com estoque igual ou abaixo do minimo configurado.")

        df = pd.DataFrame(inventario)
        df["Situacao"] = df["alerta_ruptura"].apply(lambda x: "🔴 REPOR ESTOQUE" if x else "🟢 OK")
        df["custo_unitario"] = df["custo_unitario"].apply(format_brl)
        df["preco_venda"] = df["preco_venda"].apply(format_brl)
        df["valor_estoque_custo"] = df["valor_estoque_custo"].apply(format_brl)

        cols = [
            "id",
            "Situacao",
            "nome",
            "categoria",
            "unidade",
            "estoque_atual",
            "estoque_minimo",
            "custo_unitario",
            "preco_venda",
            "valor_estoque_custo",
        ]
        st.dataframe(df[cols], use_container_width=True, hide_index=True)

# ---------------------------------------------------------------------------
# ABA 2: EXTRATO DE MOVIMENTACOES
# ---------------------------------------------------------------------------
with tab_ext:
    try:
        produtos = cadastro_service.listar_produtos(somente_ativos=False)
    except Exception:
        produtos = []

    f1, f2, f3, f4 = st.columns(4)
    prod_opts = {"Todos os Produtos": None} | {f"#{p['id']} - {p['nome']}": int(p["id"]) for p in produtos}
    with f1:
        sel_prod = st.selectbox("Produto", list(prod_opts.keys()))
    with f2:
        sel_tipo = st.selectbox(
            "Tipo de Movimentacao",
            ["TODOS", "ENTRADA_COMPRA", "SAIDA_VENDA", "AJUSTE_ENTRADA", "AJUSTE_SAIDA"],
        )
    with f3:
        dt_ini = st.date_input("De", value=date.today() - timedelta(days=30), key="est_dt_ini")
    with f4:
        dt_fim = st.date_input("Ate", value=date.today(), key="est_dt_fim")

    if dt_fim < dt_ini:
        st.warning("⚠️ A data final deve ser maior ou igual a data inicial.")
        movs = []
    else:
        try:
            movs = estoque_service.listar_movimentacoes(
                produto_id=prod_opts[sel_prod],
                tipo=sel_tipo,
                data_inicio=dt_ini,
                data_fim=dt_fim,
            )
        except Exception as exc:
            handle_exception(exc, "Erro ao consultar movimentacoes")
            movs = []

    if movs:
        df_m = pd.DataFrame(movs)[
            [
                "id",
                "created_at",
                "produto_nome",
                "tipo",
                "quantidade",
                "saldo_anterior",
                "saldo_novo",
                "referencia_modulo",
                "referencia_id",
                "motivo",
                "created_by",
            ]
        ]
        st.dataframe(df_m, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma movimentacao de estoque encontrada para os filtros selecionados.")

# ---------------------------------------------------------------------------
# ABA 3: AJUSTE MANUAL
# ---------------------------------------------------------------------------
with tab_aj:
    st.subheader("Lancar Ajuste Manual de Inventario")
    st.caption("Todo ajuste grava uma movimentacao imutavel em `movimentacoes_estoque` com motivo obrigatorio.")

    try:
        produtos_ativos = cadastro_service.listar_produtos(somente_ativos=True)
    except Exception as exc:
        handle_exception(exc, "Erro ao carregar produtos")
        produtos_ativos = []

    if not produtos_ativos:
        st.info("Cadastre produtos ativos para realizar ajustes de estoque.")
    else:
        with st.form("form_ajuste_estoque", clear_on_submit=True):
            p_map = {
                f"#{p['id']} - {p['nome']} (Saldo atual: {float(p['estoque_atual']):.2f} {p['unidade']})": int(p["id"])
                for p in produtos_ativos
            }
            sel_p = st.selectbox("Produto *", list(p_map.keys()))
            c1, c2 = st.columns(2)
            with c1:
                tipo_aj = st.selectbox("Tipo de Ajuste *", ["AJUSTE_ENTRADA", "AJUSTE_SAIDA"])
            with c2:
                qtd_aj = st.number_input("Quantidade *", min_value=0.01, value=1.0, step=1.0)
            motivo = st.text_area(
                "Motivo do Ajuste *",
                placeholder="Ex: Contagem de inventario inicial, avaria/quebra de garrafa, bonificacao...",
            )
            if st.form_submit_button("Confirmar Ajuste", type="primary"):
                try:
                    res = estoque_service.realizar_ajuste_manual(
                        produto_id=p_map[sel_p],
                        tipo=tipo_aj,
                        quantidade=float(qtd_aj),
                        motivo=motivo,
                        created_by=get_current_user_email(),
                    )
                    set_flash_message(
                        f"Ajuste #{res['movimentacao_id']} registrado para '{res['produto_nome']}': "
                        f"{res['saldo_anterior']:.2f} → {res['saldo_novo']:.2f}."
                    )
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Erro ao executar ajuste manual")
