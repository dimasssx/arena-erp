"""Modulo 05 - Vendas (Bar / Comandas / Loja) com baixa automatica de estoque e receita."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from services import cadastro_service, operacional_service, vendas_service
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
    "🍻 Vendas — Bar, Comandas & Loja",
    "PDV integrado ao Estoque e Financeiro: bloqueia vendas sem estoque, baixa o inventario "
    "e lanca a receita automaticamente ao finalizar a comanda.",
)
show_flash_message()

# Exibe comprovante da ultima venda finalizada, se houver
comprovante = st.session_state.pop("ultimo_comprovante_venda", None)
if comprovante:
    with st.container(border=True):
        st.success(f"🧾 Comprovante da Venda #{comprovante['venda_id']} — FINALIZADA")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Valor Total", format_brl(comprovante["valor_total"]))
        c2.metric("Pagamento", comprovante["forma_pagamento"])
        c3.metric("Status Financeiro", comprovante["status_financeiro"])
        c4.metric("Vencimento", format_date_br(comprovante["data_vencimento"]))
        st.caption(
            f"Cliente: {comprovante['cliente_nome']} | Origem: {comprovante['origem']} | "
            f"Lancamento Financeiro #{comprovante['lancamento_financeiro_id']}"
        )

tab_pdv, tab_hist = st.tabs(["🧾 Comandas Abertas / PDV", "📜 Historico de Vendas"])

try:
    clientes_ativos = cadastro_service.listar_clientes(somente_ativos=True)
    produtos_ativos = cadastro_service.listar_produtos(somente_ativos=True)
    reservas_ativas = operacional_service.listar_reservas_ativas_para_comanda()
except Exception as exc:
    handle_exception(exc, "Erro ao carregar dados base")
    clientes_ativos, produtos_ativos, reservas_ativas = [], [], []

# ---------------------------------------------------------------------------
# ABA 1: COMANDAS ABERTAS / PDV
# ---------------------------------------------------------------------------
with tab_pdv:
    col_nova, col_abertas = st.columns([1, 2], gap="large")

    with col_nova:
        st.subheader("Abrir Nova Comanda")
        origem = st.selectbox("Origem da Venda *", ["BAR_BALCAO", "COMANDA_RESERVA", "LOJA"])

        cli_id_sel: int | None = None
        res_id_sel: int | None = None

        if origem == "COMANDA_RESERVA":
            if reservas_ativas:
                r_map = {
                    f"Reserva #{r['id']} - {r['campo_nome']} ({r['cliente_nome']} | {format_date_br(r['data_reserva'])} {str(r['hora_inicio'])[:5]})": int(
                        r["id"]
                    )
                    for r in reservas_ativas
                }
                sel_r = st.selectbox("Reserva Ativa *", list(r_map.keys()))
                res_id_sel = r_map[sel_r]
            else:
                st.warning("Nao ha reservas ativas (AGENDADA/EM_ANDAMENTO) para vincular.")
        else:
            cli_opts = {"Consumidor Balcao (Avulso)": None} | {
                f"#{c['id']} - {c['nome']} ({c['tipo']})": int(c["id"]) for c in clientes_ativos
            }
            sel_c = st.selectbox("Cliente (opcional)", list(cli_opts.keys()))
            cli_id_sel = cli_opts[sel_c]

        if st.button("➕ Abrir Comanda", type="primary", use_container_width=True):
            try:
                vid = vendas_service.abrir_comanda(
                    origem=origem,
                    cliente_id=cli_id_sel,
                    reserva_id=res_id_sel,
                    created_by=get_current_user_email(),
                )
                set_flash_message(f"Comanda #{vid} aberta com sucesso!")
                st.rerun()
            except Exception as exc:
                handle_exception(exc, "Erro ao abrir comanda")

    with col_abertas:
        st.subheader("Comandas Abertas")
        try:
            abertas = vendas_service.listar_vendas(status="ABERTA")
        except Exception as exc:
            handle_exception(exc, "Erro ao carregar comandas abertas")
            abertas = []

        if not abertas:
            st.info("Nenhuma comanda aberta no momento. Abra uma nova comanda ao lado.")
        else:
            com_map = {
                f"Comanda #{v['id']} | {v['origem']} | {v['cliente_nome'] or 'Balcao'} | {format_brl(v['valor_total'])}": v
                for v in abertas
            }
            sel_com_label = st.selectbox("Selecione a Comanda para operar", list(com_map.keys()))
            comanda = com_map[sel_com_label]
            venda_id = int(comanda["id"])

            st.markdown(
                f"**Comanda #{venda_id}** ({comanda['origem']}) " + render_status_badge(comanda["status"]),
                unsafe_allow_html=True,
            )

            # Adicionar item (apenas produtos comercializaveis com preco > 0)
            produtos_vendaveis = [
                p for p in produtos_ativos if p["categoria"] != "INSUMO" and float(p["preco_venda"]) > 0
            ]
            if produtos_vendaveis:
                p_map = {
                    f"#{p['id']} - {p['nome']} | {format_brl(p['preco_venda'])} (Disp: {float(p['estoque_atual']):.2f} {p['unidade']})": int(
                        p["id"]
                    )
                    for p in produtos_vendaveis
                }
                ic1, ic2, ic3 = st.columns([2.5, 1, 1])
                with ic1:
                    sel_p = st.selectbox("Produto", list(p_map.keys()), key=f"pdv_prod_{venda_id}")
                with ic2:
                    qtd_item = st.number_input("Qtd", min_value=0.01, value=1.0, step=1.0, key=f"pdv_qtd_{venda_id}")
                with ic3:
                    st.write("")
                    st.write("")
                    if st.button("Adicionar", key=f"pdv_add_{venda_id}", use_container_width=True):
                        try:
                            vendas_service.adicionar_item_comanda(venda_id, p_map[sel_p], float(qtd_item))
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Nao foi possivel adicionar item")
            else:
                st.warning("Cadastre produtos ativos para vender.")

            # Lista de itens da comanda
            itens = vendas_service.listar_itens_venda(venda_id)
            if itens:
                for it in itens:
                    rc1, rc2, rc3, rc4 = st.columns([2.5, 1, 1.2, 0.8])
                    rc1.write(f"**{it['produto_nome']}**")
                    rc2.write(f"{float(it['quantidade']):.2f} {it['unidade']}")
                    rc3.write(format_brl(it["subtotal"]))
                    if rc4.button("🗑️", key=f"del_item_{it['id']}", help="Remover item"):
                        try:
                            vendas_service.remover_item_comanda(venda_id, int(it["id"]))
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao remover item")

                st.divider()
                st.markdown(f"### Total da Comanda: {format_brl(comanda['valor_total'])}")

                fc1, fc2 = st.columns(2)
                with fc1:
                    forma_pag = st.selectbox(
                        "Forma de Pagamento *",
                        ["PIX", "CARTAO_DEBITO", "CARTAO_CREDITO", "DINHEIRO", "CONTA_MENSALISTA"],
                        key=f"fp_{venda_id}",
                    )
                with fc2:
                    cli_override_id: int | None = None
                    if forma_pag == "CONTA_MENSALISTA":
                        mensalistas = [c for c in clientes_ativos if c["tipo"] == "MENSALISTA"]
                        if mensalistas:
                            m_map = {f"#{c['id']} - {c['nome']} (Venc dia {c['dia_vencimento_mensalidade']})": int(c["id"]) for c in mensalistas}
                            default_idx = 0
                            for idx, cid in enumerate(m_map.values()):
                                if cid == comanda["cliente_id"]:
                                    default_idx = idx
                                    break
                            sel_m = st.selectbox("Cliente Mensalista *", list(m_map.keys()), index=default_idx, key=f"cm_{venda_id}")
                            cli_override_id = m_map[sel_m]
                        else:
                            st.warning("Nenhum cliente MENSALISTA ativo cadastrado.")
                    else:
                        st.caption(f"Cliente vinculado: {comanda['cliente_nome'] or 'Consumidor Balcao'}")

                bc1, bc2 = st.columns(2)
                with bc1:
                    if st.button("✅ Finalizar Venda", type="primary", key=f"fin_v_{venda_id}", use_container_width=True):
                        try:
                            recibo = vendas_service.finalizar_venda(
                                venda_id=venda_id,
                                forma_pagamento=forma_pag,
                                cliente_id_override=cli_override_id,
                                created_by=get_current_user_email(),
                            )
                            st.session_state["ultimo_comprovante_venda"] = recibo
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao finalizar venda")
                with bc2:
                    if st.button("Cancelar Comanda", key=f"canc_v_{venda_id}", use_container_width=True):
                        try:
                            vendas_service.cancelar_comanda(venda_id)
                            set_flash_message(f"Comanda #{venda_id} cancelada.")
                            st.rerun()
                        except Exception as exc:
                            handle_exception(exc, "Erro ao cancelar comanda")
            else:
                st.info("Comanda vazia. Adicione produtos acima.")
                if st.button("Cancelar Comanda Vazia", key=f"canc_empty_{venda_id}"):
                    try:
                        vendas_service.cancelar_comanda(venda_id)
                        set_flash_message(f"Comanda #{venda_id} cancelada.")
                        st.rerun()
                    except Exception as exc:
                        handle_exception(exc, "Erro ao cancelar comanda")

# ---------------------------------------------------------------------------
# ABA 2: HISTORICO DE VENDAS
# ---------------------------------------------------------------------------
with tab_hist:
    h1, h2, h3, h4 = st.columns(4)
    with h1:
        v_ini = st.date_input("De", value=date.today() - timedelta(days=30), key="vh_ini")
    with h2:
        v_fim = st.date_input("Ate", value=date.today(), key="vh_fim")
    with h3:
        v_orig = st.selectbox("Origem", ["TODOS", "BAR_BALCAO", "COMANDA_RESERVA", "LOJA"])
    with h4:
        v_fp = st.selectbox(
            "Forma de Pagamento",
            ["TODOS", "PIX", "CARTAO_DEBITO", "CARTAO_CREDITO", "DINHEIRO", "CONTA_MENSALISTA"],
        )

    if v_fim < v_ini:
        st.warning("⚠️ A data final deve ser maior ou igual a data inicial.")
        historico = []
    else:
        try:
            historico = vendas_service.listar_vendas(
                status="TODOS",
                origem=v_orig,
                forma_pagamento=v_fp,
                data_inicio=v_ini,
                data_fim=v_fim,
            )
        except Exception as exc:
            handle_exception(exc, "Erro ao consultar historico de vendas")
            historico = []

    if historico:
        df_h = pd.DataFrame(historico)[
            ["id", "created_at", "origem", "cliente_nome", "reserva_id", "qtd_itens", "valor_total", "forma_pagamento", "status", "created_by"]
        ]
        total_fin = sum(float(v["valor_total"]) for v in historico if v["status"] == "FINALIZADA")
        st.metric("Total em Vendas Finalizadas no Periodo", format_brl(total_fin))
        df_h["valor_total"] = df_h["valor_total"].apply(format_brl)
        st.dataframe(df_h, use_container_width=True, hide_index=True)

        with st.expander("🧾 Consultar Comprovante / Itens de uma Venda"):
            v_map = {
                f"Venda #{v['id']} | {v['origem']} | {v['cliente_nome'] or 'Balcao'} | {format_brl(v['valor_total'])} ({v['status']})": v
                for v in historico
            }
            v_sel = v_map[st.selectbox("Selecione a venda", list(v_map.keys()), key="sel_hist_venda")]
            itens_v = vendas_service.listar_itens_venda(int(v_sel["id"]))
            st.caption(
                f"Venda #{v_sel['id']} | Status: {v_sel['status']} | Pagamento: {v_sel['forma_pagamento'] or '-'} | "
                f"Registrado por: {v_sel['created_by']}"
            )
            if itens_v:
                df_iv = pd.DataFrame(itens_v)[["produto_nome", "unidade", "quantidade", "preco_unitario", "subtotal"]]
                df_iv["preco_unitario"] = df_iv["preco_unitario"].apply(format_brl)
                df_iv["subtotal"] = df_iv["subtotal"].apply(format_brl)
                st.dataframe(df_iv, use_container_width=True, hide_index=True)
            else:
                st.info("Esta venda nao possui itens.")
    else:
        st.info("Nenhuma venda encontrada para os filtros selecionados.")
