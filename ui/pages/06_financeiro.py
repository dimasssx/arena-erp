"""Modulo 06 - Financeiro (Contas a Receber, Contas a Pagar, Fluxo de Caixa e Despesas Fixas)."""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
import streamlit as st

from services import cadastro_service, financeiro_service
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
    "💰 Gestao Financeira",
    "Contas a Receber, Contas a Pagar, conciliacao/baixas, Fluxo de Caixa consolidado e Despesas Fixas.",
)
show_flash_message()

# Sincroniza titulos vencidos automaticamente ao carregar o modulo
try:
    atualizados = financeiro_service.sincronizar_atrasos()
    if atualizados > 0:
        st.info(f"ℹ️ {atualizados} lancamento(s) vencido(s) atualizado(s) automaticamente para status **ATRASADO**.")
except Exception as exc:
    handle_exception(exc, "Erro ao sincronizar atrasos")

try:
    clientes = cadastro_service.listar_clientes(somente_ativos=False)
    fornecedores = cadastro_service.listar_fornecedores(somente_ativos=False)
except Exception:
    clientes, fornecedores = [], []

tab_rec, tab_pag, tab_fluxo, tab_fixas = st.tabs(
    ["📥 Contas a Receber", "📤 Contas a Pagar", "💹 Fluxo de Caixa", "🏢 Despesas Fixas"]
)

FORMAS_PAGAMENTO = ["PIX", "CARTAO_DEBITO", "CARTAO_CREDITO", "DINHEIRO", "TRANSFERENCIA", "BOLETO"]


def _render_lista_titulos(
    lancamentos: list[dict],
    prefix: str,
    label_acao: str,
) -> None:
    if not lancamentos:
        st.info("Nenhum lancamento encontrado para os filtros informados.")
        return

    for item in lancamentos:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([1.3, 2.2, 1.1, 1.6])
            with c1:
                st.markdown(f"**#{item['id']}** " + render_status_badge(item["status"]), unsafe_allow_html=True)
                st.caption(f"{item['categoria']} • {item['origem_modulo']}")
            with c2:
                st.write(f"**{item['descricao']}**")
                parte = item["cliente_nome"] or item["fornecedor_nome"] or "Lancamento Geral"
                st.caption(
                    f"Vinculo: {parte} | Venc.: {format_date_br(item['data_vencimento'])}"
                    + (f" | Pago em: {format_date_br(item['data_pagamento'])}" if item["data_pagamento"] else "")
                )
            with c3:
                st.metric("Valor", format_brl(item["valor"]))
            with c4:
                if item["status"] in ("PENDENTE", "ATRASADO"):
                    dt_pag = st.date_input("Data", value=date.today(), key=f"{prefix}_dt_{item['id']}")
                    fp = st.selectbox("Forma", FORMAS_PAGAMENTO, key=f"{prefix}_fp_{item['id']}")
                    b1, b2 = st.columns(2)
                    with b1:
                        if st.button(f"✅ {label_acao}", key=f"{prefix}_ok_{item['id']}", type="primary", use_container_width=True):
                            try:
                                financeiro_service.dar_baixa_lancamento(int(item["id"]), dt_pag, fp)
                                set_flash_message(f"Lancamento #{item['id']} quitado com sucesso!")
                                st.rerun()
                            except Exception as exc:
                                handle_exception(exc, "Erro ao dar baixa")
                    with b2:
                        if st.button("Cancelar", key=f"{prefix}_canc_{item['id']}", use_container_width=True):
                            try:
                                financeiro_service.cancelar_lancamento(int(item["id"]))
                                set_flash_message(f"Lancamento #{item['id']} cancelado.")
                                st.rerun()
                            except Exception as exc:
                                handle_exception(exc, "Erro ao cancelar lancamento")
                else:
                    st.caption(f"Forma: {item['forma_pagamento'] or '-'}")
                    st.caption(f"Por: {item['created_by']}")


# ---------------------------------------------------------------------------
# ABA 1: CONTAS A RECEBER
# ---------------------------------------------------------------------------
with tab_rec:
    r1, r2, r3, r4 = st.columns(4)
    with r1:
        rec_st = st.selectbox("Status", ["TODOS", "PENDENTE", "ATRASADO", "PAGO", "CANCELADO"], key="rec_st")
    with r2:
        cli_opts = {"Todos os Clientes": None} | {f"#{c['id']} - {c['nome']}": int(c["id"]) for c in clientes}
        rec_cli = st.selectbox("Cliente", list(cli_opts.keys()), key="rec_cli")
    with r3:
        rec_ini = st.date_input("Vencimento De", value=date.today() - timedelta(days=30), key="rec_ini")
    with r4:
        rec_fim = st.date_input("Vencimento Ate", value=date.today() + timedelta(days=45), key="rec_fim")

    if rec_fim < rec_ini:
        st.warning("⚠️ A data final deve ser maior ou igual a data inicial.")
        receitas = []
    else:
        try:
            receitas = financeiro_service.listar_lancamentos(
                tipo="RECEITA",
                status=rec_st,
                cliente_id=cli_opts[rec_cli],
                data_inicio=rec_ini,
                data_fim=rec_fim,
            )
        except Exception as exc:
            handle_exception(exc, "Erro ao carregar contas a receber")
            receitas = []

    _render_lista_titulos(receitas, prefix="rec", label_acao="Receber")

# ---------------------------------------------------------------------------
# ABA 2: CONTAS A PAGAR
# ---------------------------------------------------------------------------
with tab_pag:
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        pag_st = st.selectbox("Status", ["TODOS", "PENDENTE", "ATRASADO", "PAGO", "CANCELADO"], key="pag_st")
    with p2:
        forn_opts = {"Todos os Fornecedores": None} | {f"#{f['id']} - {f['razao_social']}": int(f["id"]) for f in fornecedores}
        pag_forn = st.selectbox("Fornecedor", list(forn_opts.keys()), key="pag_forn")
    with p3:
        pag_ini = st.date_input("Vencimento De", value=date.today() - timedelta(days=30), key="pag_ini")
    with p4:
        pag_fim = st.date_input("Vencimento Ate", value=date.today() + timedelta(days=45), key="pag_fim")

    if pag_fim < pag_ini:
        st.warning("⚠️ A data final deve ser maior ou igual a data inicial.")
        despesas = []
    else:
        try:
            despesas = financeiro_service.listar_lancamentos(
                tipo="DESPESA",
                status=pag_st,
                fornecedor_id=forn_opts[pag_forn],
                data_inicio=pag_ini,
                data_fim=pag_fim,
            )
        except Exception as exc:
            handle_exception(exc, "Erro ao carregar contas a pagar")
            despesas = []

    _render_lista_titulos(despesas, prefix="pag", label_acao="Pagar")

# ---------------------------------------------------------------------------
# ABA 3: FLUXO DE CAIXA
# ---------------------------------------------------------------------------
with tab_fluxo:
    fc1, fc2 = st.columns(2)
    with fc1:
        fl_ini = st.date_input("Periodo De", value=date.today() - timedelta(days=30), key="fl_ini")
    with fc2:
        fl_fim = st.date_input("Periodo Ate", value=date.today() + timedelta(days=15), key="fl_fim")

    if fl_fim < fl_ini:
        st.warning("⚠️ A data final deve ser maior ou igual a data inicial.")
        resumo = {"receitas_realizadas": 0, "despesas_realizadas": 0, "saldo_liquido": 0, "a_receber": 0, "a_pagar": 0}
        todos_fl = []
    else:
        try:
            resumo = financeiro_service.obter_resumo_fluxo_caixa(fl_ini, fl_fim)
            todos_fl = financeiro_service.listar_lancamentos_fluxo_caixa(fl_ini, fl_fim)
        except Exception as exc:
            handle_exception(exc, "Erro ao carregar fluxo de caixa")
            resumo = {"receitas_realizadas": 0, "despesas_realizadas": 0, "saldo_liquido": 0, "a_receber": 0, "a_pagar": 0}
            todos_fl = []

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Receitas Realizadas", format_brl(resumo["receitas_realizadas"]))
    m2.metric("Despesas Realizadas", format_brl(resumo["despesas_realizadas"]))
    m3.metric("Saldo Liquido", format_brl(resumo["saldo_liquido"]))
    m4.metric("A Receber", format_brl(resumo["a_receber"]))
    m5.metric("A Pagar", format_brl(resumo["a_pagar"]))

    st.divider()
    if todos_fl:
        df_fl = pd.DataFrame(todos_fl)[
            ["id", "tipo", "categoria", "descricao", "valor", "data_vencimento", "data_pagamento", "status", "forma_pagamento"]
        ]
        df_fl["valor"] = df_fl["valor"].apply(format_brl)
        st.dataframe(df_fl, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhum lancamento no periodo selecionado.")

# ---------------------------------------------------------------------------
# ABA 4: DESPESAS FIXAS
# ---------------------------------------------------------------------------
with tab_fixas:
    st.subheader("Lancar Despesa Fixa (Agua, Energia, Internet, Limpeza, etc.)")
    with st.form("form_despesa_fixa", clear_on_submit=True):
        desc_df = st.text_input("Descricao *", placeholder="Ex: Conta de Energia Eletrica - Ref. Mes Atual")
        c1, c2 = st.columns(2)
        with c1:
            val_df = st.number_input("Valor (R$) *", min_value=0.01, value=350.0, step=10.0)
            venc_df = st.date_input("Data de Vencimento *", value=date.today() + timedelta(days=5))
        with c2:
            forn_df_opts = {"Sem fornecedor vinculado": None} | {
                f"#{f['id']} - {f['razao_social']}": int(f["id"]) for f in fornecedores
            }
            sel_forn_df = st.selectbox("Fornecedor (opcional)", list(forn_df_opts.keys()))
            ja_pago = st.checkbox("Despesa ja paga hoje?")
            fp_df = st.selectbox("Forma de Pagamento (se ja paga)", FORMAS_PAGAMENTO)

        if st.form_submit_button("Registrar Despesa Fixa", type="primary"):
            try:
                lid = financeiro_service.lancar_despesa_fixa(
                    descricao=desc_df,
                    valor=float(val_df),
                    data_vencimento=venc_df,
                    fornecedor_id=forn_df_opts[sel_forn_df],
                    ja_pago=ja_pago,
                    forma_pagamento=fp_df if ja_pago else None,
                    created_by=get_current_user_email(),
                )
                set_flash_message(f"Despesa fixa #{lid} registrada com sucesso!")
                st.rerun()
            except Exception as exc:
                handle_exception(exc, "Erro ao lancar despesa fixa")
