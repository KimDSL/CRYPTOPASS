import main


def test_accueil_contient_un_mini_espace_publicitaire():
    screen = main.VaultScreen()
    assert screen.ad_slot in screen.root_layout.children
    assert screen.ad_slot.height > 0
    assert "Publicité" in screen.ad_slot.children[0].text
