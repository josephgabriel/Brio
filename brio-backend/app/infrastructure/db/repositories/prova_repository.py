from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import case
from app.application.interfaces.prova_repository import ProvaRepository
from app.infrastructure.db.models.prova import ProvaModel, PrioridadeProva
from app.domain.exceptions import ProvaComDadosVinculadosError

class SQLAlchemyProvaRepository(ProvaRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def criar(self, prova: ProvaModel) -> ProvaModel:
        self.db.add(prova)
        self.db.commit()
        self.db.refresh(prova)
        return prova
    
    def listar_por_usuario(self, usuario_id: int) -> list[ProvaModel]:
        ordem_prioridade = case(
            (ProvaModel.prioridade == PrioridadeProva.ALTA, 0),
            (ProvaModel.prioridade == PrioridadeProva.MEDIA, 1),
            (ProvaModel.prioridade == PrioridadeProva.BAIXA, 2),
            else_=3,
        )

        return (
            self.db.query(ProvaModel)
            .filter(ProvaModel.usuario_id == usuario_id)
            .order_by(ordem_prioridade, ProvaModel.data_prova.asc().nulls_last())
            .all()
        )
    
    def buscar_por_id(self, prova_id: int) -> ProvaModel | None:
        return self.db.query(ProvaModel).filter(ProvaModel.id == prova_id).first()

    def atualizar(self, prova: ProvaModel) -> ProvaModel:
        self.db.commit()
        self.db.refresh(prova)
        return prova
    
    def deletar(self, prova: ProvaModel) -> None:
        try:
            self.db.delete(prova)
            self.db.commit()
        except IntegrityError as erro:
            self.db.rollback()
            raise ProvaComDadosVinculadosError(
                "Esta prova tem matérias, sessões de estudo ou revisões vinculadas. "
                "Para não perder esse histórico, arquive a prova em vez de excluir."
            ) from erro
