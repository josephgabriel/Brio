from dataclasses import dataclass
from datetime import timedelta

from app.application.interfaces.cronograma_repository import CronogramaRepository
from app.application.interfaces.disciplina_repository import DisciplinaRepository
from app.application.interfaces.prova_repository import ProvaRepository
from app.application.interfaces.revisao_repository import RevisaoRepository
from app.application.interfaces.sessao_estudo_repository import SessaoEstudoRepository
from app.domain.regras.dashboard import (
    calcular_horas_estudadas,
    calcular_sequencia_dias_estudando,
)
from app.domain.regras.tempo import data_local, hoje_local
from app.infrastructure.db.models.prova import ProvaModel, StatusProva


@dataclass
class DashboardData:
    horas_hoje: float
    horas_semana: float
    horas_mes: float
    sequencia_dias: int
    revisoes_pendentes_hoje: int
    provas_ativas: int
    provas: list[ProvaModel]
    disciplinas_hoje: list[str]


class ObterDashboard:
    def __init__(
        self,
        prova_repository: ProvaRepository,
        sessao_repository: SessaoEstudoRepository,
        revisao_repository: RevisaoRepository,
        cronograma_repository: CronogramaRepository,
        disciplina_repository: DisciplinaRepository,
    ) -> None:
        self.prova_repository = prova_repository
        self.sessao_repository = sessao_repository
        self.revisao_repository = revisao_repository
        self.cronograma_repository = cronograma_repository
        self.disciplina_repository = disciplina_repository

    def executar(self, usuario_id: int) -> DashboardData:
        hoje = hoje_local()

        sessoes = self.sessao_repository.listar_por_usuario(usuario_id)
        finalizadas = [
            s for s in sessoes if s.finalizada_em is not None and s.duracao_minutos is not None
        ]

        duracoes_hoje = [
            s.duracao_minutos for s in finalizadas if data_local(s.finalizada_em) == hoje
        ]

        duracoes_semana = [
            s.duracao_minutos
            for s in finalizadas
            if data_local(s.finalizada_em) >= hoje - timedelta(days=6)
        ]

        duracoes_mes = [
            s.duracao_minutos
            for s in finalizadas
            if data_local(s.finalizada_em) >= hoje - timedelta(days=29)
        ]

        datas_estudadas = {data_local(s.finalizada_em) for s in finalizadas}

        provas = self.prova_repository.listar_por_usuario(usuario_id)
        provas_ativas = [p for p in provas if p.status == StatusProva.ATIVA]
        ids_ativas = {p.id for p in provas_ativas}

        # Prova arquivada sai do dia a dia: as revisões dela continuam no banco
        # (voltam se a prova for desarquivada), mas não contam aqui.
        revisoes_para_fazer = [
            r
            for r in self.revisao_repository.listar_ate_data(usuario_id, hoje)
            if r.prova_id in ids_ativas
        ]

        itens_cronograma = self.cronograma_repository.listar_por_usuario(usuario_id)
        dia_semana_hoje = hoje.weekday()
        disciplinas_hoje: list[str] = []

        for item in itens_cronograma:
            if item.dia_semana != dia_semana_hoje:
                continue
            if item.disciplina_id is None:
                nome = item.titulo
            else:
                disciplina = self.disciplina_repository.buscar_por_id(item.disciplina_id)
                # Matéria de prova arquivada também não entra no dia a dia
                if disciplina is None or disciplina.prova_id not in ids_ativas:
                    continue
                nome = item.titulo or disciplina.nome
            if nome and nome not in disciplinas_hoje:
                disciplinas_hoje.append(nome)

        return DashboardData(
            horas_hoje=calcular_horas_estudadas(duracoes_hoje),
            horas_semana=calcular_horas_estudadas(duracoes_semana),
            horas_mes=calcular_horas_estudadas(duracoes_mes),
            sequencia_dias=calcular_sequencia_dias_estudando(datas_estudadas, hoje),
            revisoes_pendentes_hoje=len(revisoes_para_fazer),
            provas_ativas=len(provas_ativas),
            provas=provas_ativas,
            disciplinas_hoje=disciplinas_hoje,
        )