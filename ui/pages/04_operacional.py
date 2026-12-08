"""Modulo 04 - Operacional (Reservas de Campos, Grade do Dia, Historico e Manutencoes)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

import pandas as pd
import streamlit as st

from services import cadastro_service, operacional_service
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
    "🏟️ Operacional — Reservas & Manutencao de Campos",
    "Agendamento com bloqueio automatico de inadimplentes e sobreposicao, aluguel de materiais, "
    "historico imutavel de status e controle de manutencoes.",
)
show_flash_message()

tab_nova, tab_gestao, tab_manut = st.tabs(
    ["📅 Nova Reserva & Grade do Dia", "📋 Gestao de Reservas", "🛠️ Manutencoes de Campos"]
)

try:
    campos_ativos = cadastro_service.listar_campos(somente_ativos=True)
    campos_todos = cadastro_service.listar_campos(somente_ativos=False)
    clientes_ativos = cadastro_service.listar_clientes(somente_ativos=True)
    materiais_ativos = cadastro_service.listar_materiais(somente_ativos=True)
except Exception as exc:
    handle_exception(exc, "Erro ao carregar cadastros base")
    campos_ativos, campos_todos, clientes_ativos, materiais_ativos = [], [], [], []

# ---------------------------------------------------------------------------
# ABA 1: NOVA RESERVA + GRADE DO DIA
# ---------------------------------------------------------------------------
with tab_nova:
    col_form, col_grade = st.columns([1.15, 1.35], gap="large")

    with col_form:
        st.subheader("Nova Reserva")
        if not campos_ativos or not clientes_ativos:
            st.info("Cadastre ao menos um **Campo ATIVO** e um **Cliente ATIVO** em Cadastros Base.")
        else:
            campo_map = {f"#{c['id']} - {c['nome']}": c for c in campos_ativos}
            cli_map = {f"#{c['id']} - {c['nome']} ({c['tipo']})": c for c in clientes_ativos}

            sel_campo_label = st.selectbox("Campo *", list(campo_map.keys()), key="res_campo")
            sel_campo = campo_map[sel_campo_label]

            sel_cli_label = st.selectbox("Cliente *", list(cli_map.keys()), key="res_cliente")
            sel_cli = cli_map[sel_cli_label]

            c1, c2, c3 = st.columns(3)
            with c1:
                data_res = st.date_input("Data *", value=date.today(), key="res_data")
            with c2:
                hora_ini = st.time_input("Inicio *", value=time(19, 0), step=timedelta(minutes=30), key="res_hini")
            with c3:
                hora_fim = st.time_input("Termino *", value=time(20, 0), step=timedelta(minutes=30), key="res_hfim")

            default_tipo_idx = 1 if sel_cli["tipo"] == "MENSALISTA" else 0
            tipo_res = st.selectbox(
                "Tipo de Reserva *",
                ["AVULSA", "MENSALISTA"],
                index=default_tipo_idx,
                key=f"res_tipo_{sel_cli['id']}",
            )

            # Calculo dinamico do valor do campo
            duracao_h = max(
                0.0,
                (datetime.combine(date.today(), hora_fim) - datetime.combine(date.today(), hora_ini)).total_seconds()
                / 3600.0,
            )
            tarifa = (
                float(sel_campo["valor_hora_mensalista"])
                if tipo_res == "MENSALISTA"
                else float(sel_campo["valor_hora_avulsa"])
            )
            valor_campo_est = round(duracao_h * tarifa, 2)

            st.markdown("**Materiais de Aluguel (opcional)**")
            materiais_escolhidos: list[dict] = []
            valor_mat_est = 0.0
            if materiais_ativos:
                for mat in materiais_ativos:
                    mc1, mc2 = st.columns([2, 1])
                    with mc1:
                        st.caption(
                            f"{mat['nome']} — {format_brl(mat['valor_aluguel'])}/un "
                            f"(Total estoque: {mat['quantidade_total']})"
                        )
                    with mc2:
                        q = st.number_input(
                            f"Qtd {mat['nome']}",
                            min_value=0,
                            max_value=int(mat["quantidade_total"]),
                            value=0,
                            step=1,
                            label_visibility="collapsed",
                            key=f"mat_qtd_{mat['id']}",
                        )
                    if q > 0:
                        materiais_escolhidos.append({"material_id": int(mat["id"]), "quantidade": int(q)})
                        valor_mat_est += q * float(mat["valor_aluguel"])
            else:
                st.caption("Nenhum material de aluguel ativo cadastrado.")

            obs_res = st.text_input("Observacao", placeholder="Ex: Jogo amistoso, aniversario, etc.")

            st.info(
                f"**Resumo Previsto:** Duracao `{duracao_h:.1f}h` | Campo: `{format_brl(valor_campo_est)}` | "
                f"Materiais: `{format_brl(valor_mat_est)}` | **Total: `{format_brl(valor_campo_est + valor_mat_est)}`**"
            )

            if st.button("✅ Confirmar Reserva", type="primary", use_container_width=True):
                try:
                    res = operacional_service.criar_reserva(
                        campo_id=int(sel_campo["id"]),
                        cliente_id=int(sel_cli["id"]),
                        data_reserva=data_res,
                        hora_inicio=hora_ini,
                        hora_fim=hora_fim,
                        tipo_reserva=tipo_res,
                        materiais_selecionados=materiais_escolhidos,
                        observacao=obs_res,
                        created_by=get_current_user_email(),
                    )
                    set_flash_message(
                        f"Reserva #{res['reserva_id']} confirmada com sucesso! "
                        f"Total: {format_brl(res['valor_total'])} (lancamento financeiro gerado automaticamente)."
                    )
                    st.rerun()
                except Exception as exc:
                    handle_exception(exc, "Nao foi possivel criar a reserva")

    with col_grade:
        st.subheader("Grade do Dia")
        data_grade = st.date_input("Consultar agenda da data", value=date.today(), key="grade_data")
        try:
            reservas_dia = operacional_service.listar_reservas(data_inicio=data_grade, data_fim=data_grade)
            manuts_dia = operacional_service.listar_manutencoes_do_dia(data_grade)
        except Exception as exc:
            handle_exception(exc, "Erro ao consultar grade")
            reservas_dia, manuts_dia = [], []

        if reservas_dia:
            df_g = pd.DataFrame(reservas_dia)[
                ["id", "campo_nome", "hora_inicio", "hora_fim", "cliente_nome", "tipo_reserva", "valor_total", "status"]
            ]
            df_g["hora_inicio"] = df_g["hora_inicio"].apply(lambda t: str(t)[:5])
            df_g["hora_fim"] = df_g["hora_fim"].apply(lambda t: str(t)[:5])
            df_g["valor_total"] = df_g["valor_total"].apply(format_brl)
            st.dataframe(df_g, use_container_width=True, hide_index=True)
        else:
            st.success(f"Nenhuma reserva registrada para {format_date_br(data_grade)}. Todos os horarios livres!")

        if manuts_dia:
            st.warning("🛠️ **Bloqueios por Manutencao nesta data:**")
            for md in manuts_dia:
                st.caption(
                    f"• **{md['campo_nome']}** ({str(md['hora_inicio'])[:5]} - {str(md['hora_fim'])[:5]}): "
                    f"{md['descricao']} [{md['status']}]"
                )

# ---------------------------------------------------------------------------
# ABA 2: GESTAO DE RESERVAS
# ---------------------------------------------------------------------------
with tab_gestao:
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        g_ini = st.date_input("De", value=date.today() - timedelta(days=7), key="g_res_ini")
    with f2:
        g_fim = st.date_input("Ate", value=date.today() + timedelta(days=30), key="g_res_fim")
    with f3:
        c_opts = {"Todos os Campos": None} | {f"#{c['id']} - {c['nome']}": int(c["id"]) for c in campos_todos}
        g_campo = st.selectbox("Campo", list(c_opts.keys()), key="g_res_campo")
    with f4:
        g_status = st.selectbox(
            "Status",
            ["TODOS", "AGENDADA", "EM_ANDAMENTO", "CONCLUIDA", "CANCELADA", "NO_SHOW"],
            key="g_res_status",
        )

    if g_fim < g_ini:
        st.warning("⚠️ A data final deve ser maior ou igual a data inicial.")
        reservas = []
    else:
        try:
            reservas = operacional_service.listar_reservas(
                data_inicio=g_ini,
                data_fim=g_fim,
                campo_id=c_opts[g_campo],
                status=g_status,
            )
        except Exception as exc:
            handle_exception(exc, "Erro ao listar reservas")
            reservas = []

    if not reservas:
        st.info("Nenhuma reserva encontrada para os filtros selecionados.")
    else:
        for r in reservas:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([1.2, 2.0, 1.1, 1.7])
                with c1:
                    st.markdown(f"**Reserva #{r['id']}**")
                    st.markdown(render_status_badge(r["status"]), unsafe_allow_html=True)
                    st.caption(f"{r['tipo_reserva']}")
                with c2:
                    st.write(f"**{r['campo_nome']}** • {format_date_br(r['data_reserva'])} ({str(r['hora_inicio'])[:5]} - {str(r['hora_fim'])[:5]})")
                    st.write(f"Cliente: **{r['cliente_nome']}**")
                with c3:
                    st.metric("Total", format_brl(r["valor_total"]))
                with c4:
                    transicoes_ui = {
                        "AGENDADA": ["EM_ANDAMENTO", "CONCLUIDA", "CANCELADA", "NO_SHOW"],
                        "EM_ANDAMENTO": ["CONCLUIDA", "CANCELADA"],
                    }
                    proximos = transicoes_ui.get(r["status"], [])
                    if proximos:
                        novo_st = st.selectbox(
                            "Alterar status para",
                            proximos,
                            key=f"sel_st_res_{r['id']}",
                        )
                        obs_st = st.text_input("Observacao da mudanca", key=f"obs_st_res_{r['id']}", placeholder="Opcional")
                        if st.button("Atualizar Status", key=f"btn_st_res_{r['id']}", use_container_width=True):
                            try:
                                operacional_service.alterar_status_reserva(
                                    int(r["id"]), novo_st, obs_st, get_current_user_email()
                                )
                                set_flash_message(f"Status da Reserva #{r['id']} atualizado para {novo_st} (historico gravado).")
                                st.rerun()
                            except Exception as exc:
                                handle_exception(exc, "Erro ao alterar status")
                    else:
                        st.caption("Reserva encerrada (status final).")
                        st.caption(f"Criado por: {r['created_by']}")

                with st.expander("Materiais e Historico de Status"):
                    mats, hist = operacional_service.listar_detalhes_reserva(int(r["id"]))
                    if mats:
                        st.markdown("**Materiais Alugados:**")
                        df_m = pd.DataFrame(mats)[["material_nome", "quantidade", "valor_unitario", "subtotal"]]
                        df_m["valor_unitario"] = df_m["valor_unitario"].apply(format_brl)
                        df_m["subtotal"] = df_m["subtotal"].apply(format_brl)
                        st.dataframe(df_m, use_container_width=True, hide_index=True)
                    st.markdown("**Linha do Tempo (reserva_historico_status):**")
                    if hist:
                        st.dataframe(
                            pd.DataFrame(hist)[["created_at", "status_anterior", "status_novo", "observacao", "created_by"]],
                            use_container_width=True,
                            hide_index=True,
                        )

# ---------------------------------------------------------------------------
# ABA 3: MANUTENCOES DE CAMPOS
# ---------------------------------------------------------------------------
with tab_manut:
    col_mf, col_ml = st.columns([1, 1.6], gap="large")
    with col_mf:
        st.subheader("Registrar Manutencao")
        if not campos_todos:
            st.info("Cadastre um campo primeiro.")
        else:
            with st.form("form_nova_manutencao", clear_on_submit=True):
                cm_map = {f"#{c['id']} - {c['nome']}": int(c["id"]) for c in campos_todos}
                sel_cm = st.selectbox("Campo *", list(cm_map.keys()))
                d1, d2 = st.columns(2)
                with d1:
                    m_dini = st.date_input("Data Inicio *", value=date.today())
                    m_hini = st.time_input("Hora Inicio *", value=time(8, 0))
                with d2:
                    m_dfim = st.date_input("Data Fim *", value=date.today())
                    m_hfim = st.time_input("Hora Fim *", value=time(12, 0))
                m_desc = st.text_area("Descricao do Servico *", placeholder="Ex: Troca de refletores, escovacao do gramado...")
                m_custo = st.number_input("Custo Estimado (R$)", min_value=0.0, value=0.0, step=50.0)
                m_status = st.selectbox("Status", ["AGENDADA", "EM_EXECUCAO", "CONCLUIDA"])
                if st.form_submit_button("Registrar Manutencao", type="primary", use_container_width=True):
                    try:
                        mid = operacional_service.registrar_manutencao(
                            campo_id=cm_map[sel_cm],
                            data_inicio=m_dini,
                            hora_inicio=m_hini,
                            data_fim=m_dfim,
                            hora_fim=m_hfim,
                            descricao=m_desc,
                            custo=float(m_custo),
                            status=m_status,
                            created_by=get_current_user_email(),
                        )
                        extra = " e despesa lancada no Financeiro." if m_custo > 0 else "."
                        set_flash_message(f"Manutencao #{mid} registrada com sucesso{extra}")
                        st.rerun()
                    except Exception as exc:
                        handle_exception(exc, "Erro ao registrar manutencao")

    with col_ml:
        st.subheader("Manutencoes Registradas")
        try:
            manuts = operacional_service.listar_manutencoes()
        except Exception as exc:
            handle_exception(exc, "Erro ao carregar manutencoes")
            manuts = []

        if manuts:
            for m in manuts:
                with st.container(border=True):
                    a1, a2, a3 = st.columns([2, 1, 1.3])
                    with a1:
                        st.markdown(f"**#{m['id']} - {m['campo_nome']}** " + render_status_badge(m["status"]), unsafe_allow_html=True)
                        st.write(m["descricao"])
                        st.caption(
                            f"{format_date_br(m['data_inicio'])} {str(m['hora_inicio'])[:5]} ate "
                            f"{format_date_br(m['data_fim'])} {str(m['hora_fim'])[:5]}"
                        )
                    with a2:
                        st.metric("Custo", format_brl(m["custo"]))
                    with a3:
                        st_opts = ["AGENDADA", "EM_EXECUCAO", "CONCLUIDA", "CANCELADA"]
                        ns = st.selectbox("Status", st_opts, index=st_opts.index(m["status"]), key=f"ms_{m['id']}")
                        if st.button("Salvar", key=f"mbtn_{m['id']}", use_container_width=True):
                            try:
                                operacional_service.alterar_status_manutencao(int(m["id"]), ns)
                                set_flash_message(f"Manutencao #{m['id']} atualizada para {ns}.")
                                st.rerun()
                            except Exception as exc:
                                handle_exception(exc, "Erro ao atualizar manutencao")
        else:
            st.info("Nenhuma manutencao registrada.")
