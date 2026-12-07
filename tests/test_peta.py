from html.parser import HTMLParser

from app import app
from seed import seed_all


class PilihanKantin(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        if tag == "option":
            self.ids.append(dict(attrs)["value"])


def test_semua_kantin_punya_peta(tmp_path, monkeypatch):
    monkeypatch.setitem(app.config, "DATABASE", str(tmp_path / "map.db"))
    with app.app_context():
        seed_all()
    client = app.test_client()
    choices = PilihanKantin()
    choices.feed(client.get("/peta/").text)
    assert len(set(choices.ids)) == 14
    for cid in choices.ids:
        page = client.get("/peta/", query_string={"kantin": cid})
        assert page.status_code == 200
        assert f'value="{cid}" selected' in page.text
        assert '<iframe src="https://maps.google.com/maps?' in page.text
        assert 'https://www.google.com/maps/search/' in page.text
    assert client.get("/peta/?kantin=9999").status_code == 404
