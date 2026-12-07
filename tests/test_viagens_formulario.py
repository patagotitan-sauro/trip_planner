from datetime import date

from django.urls import reverse

from apps.viagens.models import EstadoViagem, Viagem

DADOS = {
    "nome": "Argentina",
    "estado": "planejamento",
    "pais": "AR",
    "cidade": "Buenos Aires",
    "data_inicio": "2027-02-01",
    "data_fim": "2027-02-10",
    "numero_de_pessoas": "2",
}


def test_create_form_offers_only_planning_and_stand_by(logado):
    html = logado.get(reverse("viagens:criar")).content.decode()

    assert 'value="concluida"' not in html
    assert 'value="planejamento"' in html
    assert 'value="stand_by"' in html


def test_create_form_asks_for_country_and_city_with_brasil_as_default(logado):
    html = logado.get(reverse("viagens:criar")).content.decode()

    assert 'name="pais"' in html
    assert 'name="cidade"' in html
    assert '<option value="BR" selected>' in html


def test_create_trip_also_creates_its_first_destination(logado):
    logado.post(reverse("viagens:criar"), DADOS)

    destino = Viagem.objects.get().destinos.get()
    assert (destino.pais.code, destino.cidade) == ("AR", "Buenos Aires")


def test_create_trip_without_city_is_rejected_and_saves_nothing(logado):
    response = logado.post(reverse("viagens:criar"), {**DADOS, "cidade": ""})

    assert "Informe a cidade." in response.content.decode()
    assert not Viagem.objects.exists()


def test_create_trip_without_country_is_rejected_and_saves_nothing(logado):
    response = logado.post(reverse("viagens:criar"), {**DADOS, "pais": ""})

    assert response.status_code == 200
    assert not Viagem.objects.exists()


def test_create_planning_trip_with_dates(logado):
    response = logado.post(reverse("viagens:criar"), DADOS)

    assert response.status_code == 302
    viagem = Viagem.objects.get()
    assert (viagem.nome, viagem.estado) == ("Argentina", "planejamento")
    assert viagem.data_fim == date(2027, 2, 10)


def test_create_stand_by_trip_without_dates(logado):
    dados = {
        **DADOS,
        "estado": "stand_by",
        "data_inicio": "",
        "data_fim": "",
        "numero_de_dias": "5",
    }

    logado.post(reverse("viagens:criar"), dados)

    viagem = Viagem.objects.get()
    assert (viagem.estado, viagem.data_inicio, viagem.data_fim) == ("stand_by", None, None)
    assert viagem.numero_de_dias == 5


def test_stand_by_trip_without_a_day_count_shows_an_error(logado):
    dados = {**DADOS, "estado": "stand_by", "data_inicio": "", "data_fim": ""}

    response = logado.post(reverse("viagens:criar"), dados)

    assert response.status_code == 200
    assert "Informe o número de dias da viagem." in response.content.decode()
    assert not Viagem.objects.exists()


def test_planning_trip_does_not_ask_for_a_day_count(logado):
    html = logado.get(reverse("viagens:criar")).content.decode()

    assert 'name="numero_de_dias"' not in html


def test_planning_trip_without_dates_shows_errors_and_is_not_saved(logado):
    dados = {**DADOS, "data_inicio": "", "data_fim": ""}

    response = logado.post(reverse("viagens:criar"), dados)

    html = response.content.decode()
    assert response.status_code == 200
    assert "Informe a data de início." in html
    assert "Informe a data de fim." in html
    assert not Viagem.objects.exists()


def test_end_date_before_start_date_is_rejected(logado):
    dados = {**DADOS, "data_inicio": "2027-02-10", "data_fim": "2027-02-01"}

    response = logado.post(reverse("viagens:criar"), dados)

    assert "não pode ser anterior" in response.content.decode()
    assert not Viagem.objects.exists()


def test_blank_name_is_rejected(logado):
    response = logado.post(reverse("viagens:criar"), {**DADOS, "nome": ""})

    assert response.status_code == 200
    assert not Viagem.objects.exists()


def test_edit_changes_the_trip_and_keeps_its_state(logado):
    viagem = Viagem.objects.create(
        nome="Velho",
        estado=EstadoViagem.CONCLUIDA,
        data_inicio=date(2024, 1, 1),
        data_fim=date(2024, 1, 5),
    )
    dados = {
        "nome": "Novo",
        "numero_de_pessoas": "2",
        "data_inicio": "2024-01-01",
        "data_fim": "2024-01-06",
    }

    response = logado.post(reverse("viagens:editar", args=[viagem.pk]), dados)

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert (viagem.nome, viagem.estado, viagem.data_fim) == (
        "Novo",
        "concluida",
        date(2024, 1, 6),
    )


def test_edit_form_has_no_state_field_and_shows_current_values(logado):
    viagem = Viagem.objects.create(nome="Japão", estado=EstadoViagem.STAND_BY)

    html = logado.get(reverse("viagens:editar", args=[viagem.pk])).content.decode()

    assert 'name="estado"' not in html
    assert 'name="pais"' not in html
    assert 'name="cidade"' not in html
    assert 'value="Japão"' in html


def test_edit_stand_by_trip_does_not_require_dates(logado):
    viagem = Viagem.objects.create(nome="Japão", estado=EstadoViagem.STAND_BY, numero_de_dias=7)

    dados = {"nome": "Japão 2", "numero_de_pessoas": "2", "numero_de_dias": "7"}

    response = logado.post(reverse("viagens:editar", args=[viagem.pk]), dados)

    assert response.status_code == 302
    viagem.refresh_from_db()
    assert viagem.nome == "Japão 2"


def test_edit_form_of_a_stand_by_trip_asks_for_the_day_count(logado):
    viagem = Viagem.objects.create(nome="Japão", estado=EstadoViagem.STAND_BY, numero_de_dias=7)

    html = logado.get(reverse("viagens:editar", args=[viagem.pk])).content.decode()

    assert 'name="numero_de_dias"' in html
    assert 'value="7"' in html


def test_edit_form_of_a_planning_trip_hides_the_day_count(logado):
    viagem = Viagem.objects.create(
        nome="Sul",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 1),
        data_fim=date(2027, 3, 10),
    )

    html = logado.get(reverse("viagens:editar", args=[viagem.pk])).content.decode()

    assert 'name="numero_de_dias"' not in html


def test_edit_unknown_trip_returns_404(logado):
    assert logado.get(reverse("viagens:editar", args=[999])).status_code == 404


def test_list_links_to_create_and_edit(logado):
    viagem = Viagem.objects.create(
        nome="Japão",
        estado=EstadoViagem.PLANEJAMENTO,
        data_inicio=date(2027, 3, 1),
        data_fim=date(2027, 3, 10),
    )

    html = logado.get(reverse("viagens:inicio")).content.decode()

    assert reverse("viagens:criar") in html
    assert reverse("viagens:editar", args=[viagem.pk]) in html


def test_trip_form_and_page_have_no_budget_or_iof(logado):
    viagem = Viagem.objects.create(nome="Sul", estado=EstadoViagem.STAND_BY)

    formulario = logado.get(reverse("viagens:criar")).content.decode()
    pagina = logado.get(reverse("viagens:detalhe", args=[viagem.pk])).content.decode()

    for html in (formulario, pagina):
        assert "rçamento" not in html
        assert "IOF" not in html


def test_create_trip_without_number_of_people_is_rejected_and_saves_nothing(logado):
    dados = {k: v for k, v in DADOS.items() if k != "numero_de_pessoas"}

    response = logado.post(reverse("viagens:criar"), dados)

    assert response.status_code == 200
    assert not Viagem.objects.exists()


def test_create_trip_with_more_than_four_people_is_rejected(logado):
    response = logado.post(reverse("viagens:criar"), {**DADOS, "numero_de_pessoas": "5"})

    assert response.status_code == 200
    assert not Viagem.objects.exists()
