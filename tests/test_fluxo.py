"""
Testes do fluxo da cozinha: compra → produção → venda → reposição.
Rodar: python -m pytest -q
"""
import os
import tempfile

import pytest

_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["COZINHA_DB"] = f"sqlite:///{_db.name}"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def item(**kw):
    r = client.post("/api/items", json=kw)
    assert r.status_code == 201, r.text
    return r.json()


def get(id):
    return client.get(f"/api/items/{id}").json()


def montar_coxao():
    coxao = item(name="Coxão mole (peça)", kind="compra", unit="kg")
    emb = item(name="Embalagem", kind="compra", unit="un")
    bife = item(name="Bife coxão 129g", kind="producao", unit="un", yield_quantity=6,
                recipe=[{"component_id": coxao["id"], "quantity": 1}])
    estrog = item(name="Estrogonofe", kind="venda", selling_price=40,
                  recipe=[{"component_id": bife["id"], "quantity": 1},
                          {"component_id": emb["id"], "quantity": 1}])
    return coxao, emb, bife, estrog


def test_compra_atualiza_custo_medio():
    coxao, *_ = montar_coxao()
    client.post("/api/stock/purchase", json={"item_id": coxao["id"], "quantity": 10, "total_price": 300})
    client.post("/api/stock/purchase", json={"item_id": coxao["id"], "quantity": 10, "total_price": 400})
    c = get(coxao["id"])
    assert c["stock"] == 20
    assert c["avg_cost"] == pytest.approx(35.0)


def test_acerto_de_estoque_sem_compra_assume_custo_da_ficha():
    queijo = item(name="Queijo peça", kind="compra", unit="kg", avg_cost=36.9)
    ralado = item(name="Queijo ralado", kind="producao", unit="g", yield_quantity=1000,
                  recipe=[{"component_id": queijo["id"], "quantity": 1}])
    client.post("/api/stock/adjust", json={"item_id": ralado["id"], "counted_quantity": 6644})
    assert get(ralado["id"])["avg_cost"] == pytest.approx(0.0369)


def test_acerto_inicial_nao_puxa_o_medio_para_baixo_na_producao():
    massa = item(name="Massa", kind="compra", unit="kg")
    cozido = item(name="Massa cozida", kind="producao", unit="kg", yield_quantity=2,
                  recipe=[{"component_id": massa["id"], "quantity": 1}])
    client.post("/api/stock/purchase", json={"item_id": massa["id"], "quantity": 10, "total_price": 100})
    client.post("/api/stock/adjust", json={"item_id": cozido["id"], "counted_quantity": 1})
    client.post("/api/production", json={
        "item_id": cozido["id"], "output_quantity": 2,
        "inputs": [{"item_id": massa["id"], "quantity": 1}],
    })
    c = get(cozido["id"])
    assert c["stock"] == pytest.approx(3)
    assert c["avg_cost"] == pytest.approx(5.0)


def test_producao_usa_rendimento_real_e_calcula_desvio():
    coxao, emb, bife, _ = montar_coxao()
    client.post("/api/stock/purchase", json={"item_id": coxao["id"], "quantity": 10, "total_price": 360})
    # 5 kg brutos deveriam render 30 bifes; rendeu 27 (gordura, aparas)
    r = client.post("/api/production", json={
        "item_id": bife["id"], "output_quantity": 27,
        "inputs": [{"item_id": coxao["id"], "quantity": 5}],
    })
    assert r.status_code == 201, r.text
    p = r.json()
    assert p["expected_output"] == pytest.approx(30)
    assert p["deviation_percent"] == pytest.approx(-10.0)
    assert p["unit_cost"] == pytest.approx(180 / 27, rel=1e-3)
    assert get(coxao["id"])["stock"] == pytest.approx(5)
    assert get(bife["id"])["stock"] == pytest.approx(27)
    assert get(bife["id"])["avg_cost"] == pytest.approx(180 / 27, rel=1e-3)


def test_producao_com_ganho_de_peso_arroz():
    arroz = item(name="Arroz cru", kind="compra", unit="kg")
    porcao = item(name="Arroz porção 250g", kind="producao", unit="un", yield_quantity=10,
                  recipe=[{"component_id": arroz["id"], "quantity": 1}])
    client.post("/api/stock/purchase", json={"item_id": arroz["id"], "quantity": 5, "total_price": 30})
    p = client.post("/api/production", json={
        "item_id": porcao["id"], "output_quantity": 21,
        "inputs": [{"item_id": arroz["id"], "quantity": 2}],
    }).json()
    assert p["deviation_percent"] == pytest.approx(5.0)
    assert p["unit_cost"] == pytest.approx(12 / 21, rel=1e-3)


def test_venda_baixa_porcoes_e_embalagem_nao_o_cru():
    coxao, emb, bife, estrog = montar_coxao()
    client.post("/api/stock/purchase", json={"item_id": coxao["id"], "quantity": 10, "total_price": 360})
    client.post("/api/stock/purchase", json={"item_id": emb["id"], "quantity": 100, "total_price": 90})
    client.post("/api/production", json={"item_id": bife["id"], "output_quantity": 30,
                                         "inputs": [{"item_id": coxao["id"], "quantity": 5}]})
    r = client.post("/api/sales", json={"lines": [{"item_id": estrog["id"], "quantity": 4}]})
    assert r.status_code == 201, r.text
    assert r.json()["total"] == 160
    assert get(bife["id"])["stock"] == pytest.approx(26)
    assert get(emb["id"])["stock"] == pytest.approx(96)
    assert get(coxao["id"])["stock"] == pytest.approx(5)  # cru não mexe na venda


def test_desfazer_venda_devolve_estoque():
    coxao, emb, bife, estrog = montar_coxao()
    client.post("/api/production", json={"item_id": bife["id"], "output_quantity": 12,
                                         "inputs": [{"item_id": coxao["id"], "quantity": 2}]})
    client.post("/api/sales", json={"lines": [{"item_id": estrog["id"], "quantity": 3}]})
    sale_id = client.get("/api/sales").json()[0]["id"]
    assert client.delete(f"/api/sales/{sale_id}").status_code == 204
    assert get(bife["id"])["stock"] == pytest.approx(12)


def test_custo_da_ficha_em_cadeia_peito_bife_file():
    peito = item(name="Peito de frango", kind="compra", unit="kg", avg_cost=20)
    bife = item(name="Bife de frango", kind="producao", unit="un", yield_quantity=8,
                recipe=[{"component_id": peito["id"], "quantity": 1}])
    tiras = item(name="Tiras de frango", kind="producao", unit="kg", yield_quantity=1,
                 recipe=[{"component_id": bife["id"], "quantity": 8}])
    prato = item(name="Estrogonofe de frango", kind="venda", selling_price=30,
                 recipe=[{"component_id": tiras["id"], "quantity": 0.15}])
    assert get(bife["id"])["unit_cost"] == pytest.approx(2.5)
    assert get(tiras["id"])["unit_cost"] == pytest.approx(20)
    p = get(prato["id"])
    assert p["unit_cost"] == pytest.approx(3.0)
    assert p["cmv_percent"] == pytest.approx(10.0)


def montar_prato_com_prato():
    """Porção de arroz (prato, com pote) usada dentro do Estrogonofe."""
    arroz = item(name="Arroz cozido porção", kind="producao", unit="un", yield_quantity=10, avg_cost=0)
    pote = item(name="Pote 200 ml", kind="compra", unit="un", avg_cost=0.6)
    marmita = item(name="Marmita 750 ml", kind="compra", unit="un", avg_cost=1.8)
    bife = item(name="Bife", kind="compra", unit="un", avg_cost=5.0)
    arroz_cru = item(name="Arroz cru", kind="compra", unit="kg", avg_cost=6.0)
    client.put(f"/api/items/{arroz['id']}", json={"name": "Arroz cozido porção", "kind": "producao", "unit": "un",
                                                  "yield_quantity": 10,
                                                  "recipe": [{"component_id": arroz_cru["id"], "quantity": 1}]})
    porcao = item(name="Porção de arroz", kind="venda", selling_price=5,
                  recipe=[{"component_id": arroz["id"], "quantity": 1},
                          {"component_id": pote["id"], "quantity": 1}])
    estrog = item(name="Estrogonofe", kind="venda", selling_price=30,
                  recipe=[{"component_id": bife["id"], "quantity": 1},
                          {"component_id": porcao["id"], "quantity": 1},
                          {"component_id": marmita["id"], "quantity": 1}])
    return arroz, pote, marmita, bife, porcao, estrog


def test_prato_pode_usar_outro_prato_e_o_custo_entra_inteiro():
    arroz, pote, marmita, bife, porcao, estrog = montar_prato_com_prato()
    assert get(porcao["id"])["unit_cost"] == pytest.approx(0.6 + 0.6)          # arroz 0,60 + pote 0,60
    assert get(estrog["id"])["unit_cost"] == pytest.approx(5.0 + 1.2 + 1.8)    # bife + porção + marmita
    c = client.get(f"/api/items/{estrog['id']}/cost").json()
    linha = next(l for l in c["lines"] if l["name"] == "Porção de arroz")
    assert linha["kind"] == "venda" and linha["total"] == pytest.approx(1.2)
    assert linha["includes"] == ["Arroz cozido porção", "Pote 200 ml"]
    # mudar o custo do prato de dentro muda o de fora
    client.put(f"/api/items/{pote['id']}", json={"name": "Pote 200 ml", "kind": "compra", "unit": "un",
                                                 "avg_cost": 1.0})
    assert get(estrog["id"])["unit_cost"] == pytest.approx(5.0 + 1.6 + 1.8)


def test_venda_de_prato_com_prato_baixa_os_componentes_do_prato_de_dentro():
    arroz, pote, marmita, bife, porcao, estrog = montar_prato_com_prato()
    for i in (arroz, pote, marmita, bife):
        client.post("/api/stock/adjust", json={"item_id": i["id"], "counted_quantity": 20})
    r = client.post("/api/sales", json={"lines": [{"item_id": estrog["id"], "quantity": 3}]})
    assert r.status_code == 201, r.text
    assert get(bife["id"])["stock"] == pytest.approx(17)
    assert get(arroz["id"])["stock"] == pytest.approx(17)
    assert get(pote["id"])["stock"] == pytest.approx(17)
    assert get(marmita["id"])["stock"] == pytest.approx(17)
    assert get(porcao["id"])["stock"] == 0          # prato não tem estoque
    sale_id = client.get("/api/sales").json()[0]["id"]
    client.delete(f"/api/sales/{sale_id}")
    assert get(arroz["id"])["stock"] == pytest.approx(20)
    assert get(pote["id"])["stock"] == pytest.approx(20)


def test_reposicao_desce_pelo_prato_de_dentro():
    arroz, pote, marmita, bife, porcao, estrog = montar_prato_com_prato()
    client.post("/api/sales", json={"lines": [{"item_id": estrog["id"], "quantity": 12}]})
    rep = client.get("/api/reports/replenishment").json()
    nomes = {r["name"] for r in rep["buy"]} | {r["name"] for r in rep["produce"]}
    assert {"Pote 200 ml", "Arroz cozido porção", "Arroz cru"} <= nomes


def test_prato_dentro_de_prato_regras():
    arroz, pote, marmita, bife, porcao, estrog = montar_prato_com_prato()
    # ficha circular entre pratos
    r = client.put(f"/api/items/{porcao['id']}", json={"name": "Porção de arroz", "kind": "venda",
                                                       "recipe": [{"component_id": estrog["id"], "quantity": 1}]})
    assert r.status_code == 400
    # prato usado em outro prato pode continuar prato (salvar de novo funciona)
    r = client.put(f"/api/items/{porcao['id']}", json={"name": "Porção de arroz", "kind": "venda", "selling_price": 6,
                                                       "recipe": [{"component_id": arroz["id"], "quantity": 1}]})
    assert r.status_code == 200, r.text
    # item usado por um produzido não pode virar prato
    molho = item(name="Molho", kind="producao", unit="kg", yield_quantity=1,
                 recipe=[{"component_id": arroz["id"], "quantity": 1}])
    r = client.put(f"/api/items/{arroz['id']}", json={"name": "Arroz cozido porção", "kind": "venda"})
    assert r.status_code == 400
    assert molho


def test_produzido_mostra_custo_da_receita_e_custo_por_unidade():
    tomate = item(name="Tomate", kind="compra", unit="kg", avg_cost=10)
    molho = item(name="Molho", kind="producao", unit="g", yield_quantity=3000,
                 recipe=[{"component_id": tomate["id"], "quantity": 1.5}])
    m = get(molho["id"])
    assert m["recipe_cost"] == pytest.approx(15.0)       # uma receita
    assert m["unit_cost"] == pytest.approx(0.005)        # R$ 5,00/kg
    assert get(tomate["id"])["recipe_cost"] is None


def _espaguete_em_porcoes():
    massa = item(name="Massa crua", kind="compra", unit="kg", avg_cost=10)
    porcao = item(name="Espaguete porção", kind="producao", unit="un", yield_quantity=10,
                  portion_size=300, portion_unit="g",
                  recipe=[{"component_id": massa["id"], "quantity": 1.5}])
    client.post("/api/production", json={"item_id": porcao["id"], "output_quantity": 10,
                                         "inputs": [{"item_id": massa["id"], "quantity": 1.5}]})
    prato = item(name="Espaguete ao sugo", kind="venda", selling_price=20,
                 recipe=[{"component_id": porcao["id"], "quantity": 1}])
    return massa, porcao, prato


def test_trocar_porcao_por_kg_converte_estoque_custo_e_fichas():
    massa, porcao, prato = _espaguete_em_porcoes()
    assert get(porcao["id"])["avg_cost"] == pytest.approx(1.5)        # R$ 1,50 por porção
    r = client.put(f"/api/items/{porcao['id']}", json={
        "name": "Espaguete cozido", "kind": "producao", "unit": "kg", "yield_quantity": 3,
        "recipe": [{"component_id": massa["id"], "quantity": 1.5}]})
    assert r.status_code == 200, r.text
    p = r.json()
    assert p["stock"] == pytest.approx(3.0)            # 10 porções de 300 g
    assert p["avg_cost"] == pytest.approx(5.0)         # R$ 5,00/kg
    assert p["unit_cost"] == pytest.approx(5.0)
    linha = get(prato["id"])["recipe"][0]
    assert linha["quantity"] == pytest.approx(0.3)     # 1 porção → 0,3 kg
    assert get(prato["id"])["unit_cost"] == pytest.approx(1.5)   # o prato não muda de custo


def test_trocar_g_por_kg_converte():
    molho = item(name="Molho", kind="producao", unit="g", yield_quantity=1000)
    client.post("/api/stock/adjust", json={"item_id": molho["id"], "counted_quantity": 2500})
    r = client.put(f"/api/items/{molho['id']}", json={"name": "Molho", "kind": "producao", "unit": "kg",
                                                      "yield_quantity": 1})
    assert r.status_code == 200, r.text
    assert r.json()["stock"] == pytest.approx(2.5)


def test_trocar_un_por_kg_sem_peso_da_porcao_com_estoque_e_bloqueado():
    massa = item(name="Massa crua", kind="compra", unit="kg", avg_cost=10)
    porcao = item(name="Porção", kind="producao", unit="un", yield_quantity=10,
                  recipe=[{"component_id": massa["id"], "quantity": 1.5}])
    client.post("/api/stock/adjust", json={"item_id": porcao["id"], "counted_quantity": 12})
    r = client.put(f"/api/items/{porcao['id']}", json={"name": "Porção", "kind": "producao", "unit": "kg",
                                                       "yield_quantity": 3})
    assert r.status_code == 400
    assert get(porcao["id"])["stock"] == 12 and get(porcao["id"])["unit"] == "un"


def test_ficha_circular_e_prato_em_item_produzido_sao_bloqueados():
    a = item(name="A", kind="producao", unit="kg", yield_quantity=1)
    b = item(name="B", kind="producao", unit="kg", yield_quantity=1,
             recipe=[{"component_id": a["id"], "quantity": 1}])
    r = client.put(f"/api/items/{a['id']}", json={"name": "A", "kind": "producao", "unit": "kg",
                                                  "yield_quantity": 1,
                                                  "recipe": [{"component_id": b["id"], "quantity": 1}]})
    assert r.status_code == 400
    prato = item(name="Prato", kind="venda", recipe=[{"component_id": a["id"], "quantity": 1}])
    r = client.post("/api/items", json={"name": "C", "kind": "producao", "unit": "kg",
                                        "recipe": [{"component_id": prato["id"], "quantity": 1}]})
    assert r.status_code == 400


def test_reposicao_desce_pela_cadeia_e_arredonda_pacote():
    batata = item(name="Batata palito", kind="compra", unit="kg", pack_size=2, pack_label="pacote")
    porcao = item(name="Batata porção 200g", kind="producao", unit="un", yield_quantity=10,
                  coverage_days=3, recipe=[{"component_id": batata["id"], "quantity": 2}])
    frita = item(name="Batata frita", kind="venda", selling_price=15,
                 recipe=[{"component_id": porcao["id"], "quantity": 1}])
    client.post("/api/stock/purchase", json={"item_id": batata["id"], "quantity": 2, "total_price": 22})
    client.post("/api/production", json={"item_id": porcao["id"], "output_quantity": 10,
                                         "inputs": [{"item_id": batata["id"], "quantity": 2}]})
    # vende 8 porções: sobra 2
    client.post("/api/sales", json={"lines": [{"item_id": frita["id"], "quantity": 8}]})
    rep = client.get("/api/reports/replenishment").json()
    prod = {r["name"]: r for r in rep["produce"]}
    buy = {r["name"]: r for r in rep["buy"]}
    assert "Batata porção 200g" in prod
    p = prod["Batata porção 200g"]
    assert p["suggested"] == pytest.approx(p["target"] - 2, abs=1)
    assert p["suggested"] == int(p["suggested"])
    # a produção sugerida consome batata que não tem → compra em pacotes de 2 kg
    b = buy["Batata palito"]
    assert b["for_production"] > 0
    assert b["suggested"] % 2 == 0
    assert b["packs"] == b["suggested"] / 2


def test_lote_minimo_nhoque():
    farinha = item(name="Farinha", kind="compra", unit="kg", avg_cost=5)
    nhoque = item(name="Nhoque porção", kind="producao", unit="un", yield_quantity=8,
                  min_batch=16, coverage_days=12,
                  recipe=[{"component_id": farinha["id"], "quantity": 1}])
    prato = item(name="Nhoque ao sugo", kind="venda",
                 recipe=[{"component_id": nhoque["id"], "quantity": 1}])
    client.post("/api/production", json={"item_id": nhoque["id"], "output_quantity": 2,
                                         "inputs": [{"item_id": farinha["id"], "quantity": 0.25}]})
    client.post("/api/sales", json={"lines": [{"item_id": prato["id"], "quantity": 1}]})
    rep = client.get("/api/reports/replenishment").json()
    n = next(r for r in rep["produce"] if r["name"] == "Nhoque porção")
    assert n["suggested"] >= 16


def test_versao_exposta():
    from app.version import __version__
    v = client.get("/api/version").json()
    assert v["version"] == __version__
    assert "lan_url" in v   # endereço para abrir no celular (pode ser None sem rede)


def test_ficha_em_gramas_para_item_em_kg():
    macarrao = item(name="Macarrão espaguete", kind="compra", unit="kg",
                    pack_size=0.5, pack_label="pacote", avg_cost=11.8)
    prato = item(name="Espaguete", kind="venda", selling_price=30,
                 recipe=[{"component_id": macarrao["id"], "quantity": 300, "unit": "g"}])
    assert prato["recipe"][0]["quantity"] == pytest.approx(0.3)
    assert prato["unit_cost"] == pytest.approx(3.54)
    r = client.post("/api/items", json={"name": "Errado", "kind": "venda",
                                        "recipe": [{"component_id": macarrao["id"], "quantity": 1, "unit": "L"}]})
    assert r.status_code == 400


def test_compra_em_gramas_e_em_pacotes():
    macarrao = item(name="Macarrão", kind="compra", unit="kg", pack_size=0.5)
    # 10 pacotes de 500 g a R$ 5,90 cada = 5 kg por R$ 59 → R$ 11,80/kg
    r = client.post("/api/stock/purchase", json={"item_id": macarrao["id"], "quantity": 5000,
                                                 "unit": "g", "total_price": 59})
    assert r.status_code == 200, r.text
    m = get(macarrao["id"])
    assert m["stock"] == pytest.approx(5)
    assert m["avg_cost"] == pytest.approx(11.8)


def test_ficha_lembra_unidade_digitada():
    tomate = item(name="Tomate", kind="compra", unit="kg", avg_cost=10.9)
    base = item(name="Base molho", kind="producao", unit="g", yield_quantity=3000,
                recipe=[{"component_id": tomate["id"], "quantity": 1500, "unit": "g"}])
    linha = base["recipe"][0]
    assert linha["quantity"] == pytest.approx(1.5)          # gravado em kg
    assert (linha["display_quantity"], linha["display_unit"]) == (1500, "g")  # exibido como digitado
    assert base["unit_cost"] == pytest.approx(16.35 / 3000, rel=1e-4)  # custo por g com precisão
    detalhe = client.get(f"/api/items/{base['id']}/cost").json()["lines"][0]
    assert (detalhe["display_quantity"], detalhe["display_unit"]) == (1500, "g")


def test_banco_antigo_sem_coluna_unit_e_migrado(tmp_path):
    import sqlite3
    from sqlalchemy import create_engine
    import app.database as database
    db_file = tmp_path / "antigo.db"
    con = sqlite3.connect(db_file)
    con.execute("CREATE TABLE recipe_lines (id INTEGER PRIMARY KEY, parent_id INTEGER, component_id INTEGER, quantity FLOAT, position INTEGER)")
    con.commit(); con.close()
    original = database.engine
    database.engine = create_engine(f"sqlite:///{db_file}")
    try:
        database.init_db()
    finally:
        database.engine.dispose(); database.engine = original
    cols = [r[1] for r in sqlite3.connect(db_file).execute("PRAGMA table_info(recipe_lines)")]
    assert "unit" in cols


def test_porcao_com_peso_rendimento_em_kg():
    macarrao = item(name="Macarrão", kind="compra", unit="kg", avg_cost=11.8)
    porcao = item(name="Porção espaguete", kind="producao", unit="un",
                  portion_size=300, portion_unit="g", yield_quantity=3, yield_unit="kg",
                  recipe=[{"component_id": macarrao["id"], "quantity": 1500, "unit": "g"}])
    assert porcao["yield_quantity"] == pytest.approx(10)          # 3 kg ÷ 300 g
    assert (porcao["yield_display"], porcao["yield_unit"]) == (3, "kg")
    assert porcao["unit_cost"] == pytest.approx(1.77)              # 17,70 ÷ 10
    assert "g" in porcao["units"] and "un" in porcao["units"]
    # prato usando 150 g da porção = meia porção
    prato = item(name="Espaguete kids", kind="venda", selling_price=20,
                 recipe=[{"component_id": porcao["id"], "quantity": 150, "unit": "g"}])
    assert prato["recipe"][0]["quantity"] == pytest.approx(0.5)
    assert (prato["recipe"][0]["display_quantity"], prato["recipe"][0]["display_unit"]) == (150, "g")
    # produção pesada em kg: 1,5 kg cru rendeu 3,3 kg cozido = 11 porções
    client.post("/api/stock/purchase", json={"item_id": macarrao["id"], "quantity": 5, "total_price": 59})
    p = client.post("/api/production", json={"item_id": porcao["id"], "output_quantity": 3.3, "output_unit": "kg",
                                             "inputs": [{"item_id": macarrao["id"], "quantity": 1.5}]}).json()
    assert p["output_quantity"] == pytest.approx(11)
    assert p["deviation_percent"] == pytest.approx(10.0)
    # sem peso da porção, rendimento em kg é recusado
    r = client.post("/api/items", json={"name": "Sem peso", "kind": "producao", "unit": "un",
                                        "yield_quantity": 3, "yield_unit": "kg"})
    assert r.status_code == 400


def test_perda_aumenta_so_o_custo_nao_a_quantidade():
    cebola = item(name="Cebola", kind="compra", unit="kg", avg_cost=9.0, loss_percent=10)
    peito = item(name="Peito congelado", kind="compra", unit="kg", avg_cost=18.0, loss_percent=20)
    molho = item(name="Molho", kind="producao", unit="g", yield_quantity=1000, recipe=[
        {"component_id": cebola["id"], "quantity": 450, "unit": "g"},                     # usa 10% do item
        {"component_id": peito["id"], "quantity": 400, "unit": "g", "loss_percent": 25},   # ignorado: vale o cadastro
    ])
    l_ceb, l_pei = molho["recipe"]
    assert l_ceb["effective_loss"] == 10 and l_ceb["loss_percent"] is None
    assert l_ceb["cost_quantity"] == pytest.approx(0.5)             # custo de 450 g com 10% de perda = custo de 500 g
    assert l_pei["effective_loss"] == 20 and l_pei["loss_percent"] is None
    assert l_pei["cost_quantity"] == pytest.approx(0.4 / 0.8)
    assert (l_ceb["display_quantity"], l_ceb["display_unit"]) == (450, "g")
    custo = 0.5 * 9.0 + (0.4 / 0.8) * 18.0
    assert molho["unit_cost"] == pytest.approx(custo / 1000, rel=1e-4)
    # prato com 300 g de peito: o custo considera a perda, mas a venda baixa só os 300 g
    prato = item(name="Frango grelhado", kind="venda", selling_price=30,
                 recipe=[{"component_id": peito["id"], "quantity": 300, "unit": "g"}])
    client.post("/api/stock/purchase", json={"item_id": peito["id"], "quantity": 10, "total_price": 180})
    client.post("/api/sales", json={"lines": [{"item_id": prato["id"], "quantity": 2}]})
    assert get(peito["id"])["stock"] == pytest.approx(10 - 2 * 0.3)
    assert get(prato["id"])["unit_cost"] == pytest.approx(0.375 * 18.0)
    # mudar a perda padrão do item atualiza as fichas que usam o padrão
    client.put(f"/api/items/{cebola['id']}", json={"name": "Cebola", "kind": "compra", "unit": "kg", "loss_percent": 0})
    assert get(molho["id"])["recipe"][0]["cost_quantity"] == pytest.approx(0.45)


def test_lucro_sobre_custo_preco_ifood_e_canal_de_venda():
    mac = item(name="Porção", kind="compra", unit="un", avg_cost=5.32)
    prato = item(name="Ao sugo", kind="venda", selling_price=15.96,
                 recipe=[{"component_id": mac["id"], "quantity": 1}])
    assert prato["markup_percent"] == pytest.approx(200.0)        # 5,32 × 3 = 15,96
    assert prato["ifood_price"] == pytest.approx(22.80)            # 15,96 ÷ 0,70
    assert client.get("/api/settings").json() == {"ifood_fee_percent": 30.0}
    assert client.put("/api/settings", json={"ifood_fee_percent": 25}).json()["ifood_fee_percent"] == 25
    assert get(prato["id"])["ifood_price"] == pytest.approx(21.28)  # 15,96 ÷ 0,75
    detalhe = client.get(f"/api/items/{prato['id']}/cost").json()
    assert detalhe["markup_percent"] == pytest.approx(200.0)
    assert detalhe["suggested_prices"]["Lucro 100%"] == pytest.approx(10.64)
    # venda no iFood usa o preço iFood
    r = client.post("/api/sales", json={"channel": "ifood", "lines": [{"item_id": prato["id"], "quantity": 2}]})
    assert r.json()["total"] == pytest.approx(42.56)
    assert client.get("/api/sales").json()[0]["channel"] == "ifood"
    assert client.put("/api/settings", json={"ifood_fee_percent": 95}).status_code == 422


def test_reposicao_vem_das_vendas_e_nao_da_producao():
    feijao = item(name="Feijão", kind="compra", unit="kg", avg_cost=9.9, loss_percent=10,
                  coverage_days=15, pack_size=1, pack_label="pacote")
    porcao = item(name="Porção feijão", kind="producao", unit="un", yield_quantity=10, coverage_days=3,
                  recipe=[{"component_id": feijao["id"], "quantity": 1}])
    prato = item(name="Prato feito", kind="venda", selling_price=25,
                 recipe=[{"component_id": porcao["id"], "quantity": 1}])
    client.post("/api/stock/purchase", json={"item_id": feijao["id"], "quantity": 1, "total_price": 9.9})
    # produção de teste: gastou 1 kg, mas sem vendas não há demanda → nada a comprar
    client.post("/api/production", json={"item_id": porcao["id"], "output_quantity": 10,
                                         "inputs": [{"item_id": feijao["id"], "quantity": 1}]})
    rep = client.get("/api/reports/replenishment").json()
    assert rep["has_sales"] is False and rep["buy"] == [] and rep["produce"] == []
    # vendeu 6 pratos hoje → média 6 ÷ 6 dias = 1 prato/dia = 1 porção/dia = 0,1 kg de feijão/dia
    client.post("/api/sales", json={"lines": [{"item_id": prato["id"], "quantity": 6}]})
    rep = client.get("/api/reports/replenishment").json()
    assert rep["has_sales"] is True and rep["history_days"] < 1
    # porções: estoque 4, alvo 1/dia × 3 dias = 3 → não precisa produzir
    assert all(r["name"] != "Porção feijão" for r in rep["produce"])
    f = next(r for r in rep["buy"] if r["name"] == "Feijão")
    assert f["daily"] == pytest.approx(0.1)                 # a perda não aumenta a quantidade
    assert f["target"] == pytest.approx(1.5)                # 0,1 kg × 15 dias
    assert f["chain_stock"] == pytest.approx(0.4)           # 4 porções prontas = 0,4 kg de feijão
    assert f["suggested"] == pytest.approx(2)               # falta 1,1 kg → 2 pacotes de 1 kg


def test_reposicao_porcoes_prontas_evitam_compra():
    coxao = item(name="Coxão", kind="compra", unit="kg", coverage_days=6)
    bife = item(name="Bife", kind="producao", unit="un", yield_quantity=6, coverage_days=6,
                recipe=[{"component_id": coxao["id"], "quantity": 1}])
    prato = item(name="Milanesa", kind="venda", recipe=[{"component_id": bife["id"], "quantity": 1}])
    client.post("/api/production", json={"item_id": bife["id"], "output_quantity": 60,
                                         "inputs": [{"item_id": coxao["id"], "quantity": 10}]})
    client.post("/api/stock/adjust", json={"item_id": coxao["id"], "counted_quantity": 0})
    client.post("/api/sales", json={"lines": [{"item_id": prato["id"], "quantity": 6}]})
    rep = client.get("/api/reports/replenishment").json()
    # 1 bife/dia; 54 bifes prontos cobrem muito mais que 6 dias → nada a produzir nem comprar
    assert rep["produce"] == [] and rep["buy"] == []


def test_item_comprado_vendido_direto_sem_cadastrar_prato():
    coca = item(name="Coca-Cola lata", kind="compra", unit="un", avg_cost=2.5, loss_percent=0,
                pack_size=12, pack_label="fardo", coverage_days=6, selling_price=7.5)
    assert coca["direct_sale"] is True
    assert coca["markup_percent"] == pytest.approx(200.0)       # 2,50 × 3 = 7,50
    assert coca["ifood_price"] == pytest.approx(10.71, abs=0.01)
    client.post("/api/stock/purchase", json={"item_id": coca["id"], "quantity": 12, "total_price": 30})
    r = client.post("/api/sales", json={"lines": [{"item_id": coca["id"], "quantity": 6}]})
    assert r.status_code == 201 and r.json()["total"] == pytest.approx(45)
    assert get(coca["id"])["stock"] == pytest.approx(6)         # a venda tira do próprio item
    # 6 latas ÷ 6 dias = 1/dia × 6 dias de cobertura = 6; estoque 6 → nada a comprar
    assert client.get("/api/reports/replenishment").json()["buy"] == []
    client.post("/api/sales", json={"lines": [{"item_id": coca["id"], "quantity": 6}]})
    b = next(x for x in client.get("/api/reports/replenishment").json()["buy"] if x["name"] == "Coca-Cola lata")
    assert b["daily"] == pytest.approx(2) and b["packs"] == 1   # alvo 12, estoque 0 → 1 fardo
    # desfazer devolve ao estoque
    client.delete(f"/api/sales/{client.get('/api/sales').json()[0]['id']}")
    assert get(coca["id"])["stock"] == pytest.approx(6)
    # sem preço não é vendável
    agua = item(name="Água", kind="compra", unit="un")
    assert agua["direct_sale"] is False
    assert client.post("/api/sales", json={"lines": [{"item_id": agua["id"], "quantity": 1}]}).status_code == 400


def test_categoria_e_ordem_arrastada():
    a = item(name="Suco", kind="compra", unit="un")
    b = item(name="Água", kind="compra", unit="un", category=" Bebidas ")
    c = item(name="Arroz cru", kind="compra", unit="kg")
    assert get(b["id"])["category"] == "Bebidas"
    # item novo vai para o fim
    assert get(c["id"])["sort_order"] > get(a["id"])["sort_order"]
    r = client.put("/api/items/order", json={"groups": [
        {"category": "Grãos", "ids": [c["id"]]},
        {"category": "Bebidas", "ids": [b["id"], a["id"]]},
    ]})
    assert r.status_code == 200
    names = [i["name"] for i in client.get("/api/items?kind=compra").json()]
    assert names.index("Arroz cru") < names.index("Água") < names.index("Suco")
    assert get(a["id"])["category"] == "Bebidas" and get(c["id"])["category"] == "Grãos"
    # salvar o item sem mandar a categoria não apaga a categoria
    client.put(f"/api/items/{a['id']}", json={"name": "Suco", "kind": "compra", "unit": "un"})
    assert get(a["id"])["category"] == "Bebidas"
    # mandar vazia tira
    client.put(f"/api/items/{a['id']}", json={"name": "Suco", "kind": "compra", "unit": "un", "category": ""})
    assert get(a["id"])["category"] is None


def test_ficha_guarda_a_ordem_das_linhas():
    emb = item(name="Embalagem Marmita", kind="compra", unit="un")
    queijo = item(name="Queijo", kind="compra", unit="kg")
    oregano = item(name="Orégano", kind="compra", unit="kg")
    prato = item(name="Espaguete", kind="venda", unit="un", recipe=[
        {"component_id": emb["id"], "quantity": 1},
        {"component_id": queijo["id"], "quantity": 0.03},
        {"component_id": oregano["id"], "quantity": 0.001},
    ])
    ordem = lambda: [l["component_name"] for l in get(prato["id"])["recipe"]]
    assert ordem() == ["Embalagem Marmita", "Queijo", "Orégano"]
    # linhas arrastadas: o orégano sobe para o topo e a embalagem vai para o fim
    r = client.put(f"/api/items/{prato['id']}", json={"name": "Espaguete", "kind": "venda", "unit": "un", "recipe": [
        {"component_id": oregano["id"], "quantity": 0.001},
        {"component_id": queijo["id"], "quantity": 0.03},
        {"component_id": emb["id"], "quantity": 1},
    ]})
    assert r.status_code == 200, r.text
    assert ordem() == ["Orégano", "Queijo", "Embalagem Marmita"]


def test_telas_pedem_scripts_da_versao_atual():
    from app.version import __version__
    r = client.get("/itens.html")
    assert r.status_code == 200
    assert f'src="/js/api.js?v={__version__}"' in r.text
    assert f'href="/css/app.css?v={__version__}"' in r.text
    assert r.headers["cache-control"] == "no-cache"
    assert client.get(f"/js/api.js?v={__version__}").status_code == 200
    assert client.get("/").status_code == 200 and "api.js?v=" in client.get("/").text


def test_tela_guardada_de_versao_anterior_recebe_a_pagina_nova():
    r = client.get("/itens.html", headers={"If-None-Match": '"etag-antigo"', "If-Modified-Since": "Fri, 18 Dec 2026 00:00:00 GMT"})
    assert r.status_code == 200 and "api.js?v=" in r.text
