"""Tests du pont QR : génération PNG et décodage d'images."""

from mobile import qr_bridge

PAYLOAD = {"v": 1, "service": "ServiceTest", "identifiant": "cle",
           "algo": "RSA", "keys": {"n": 3233}}


def test_encode_payload_png_cree_un_png(tmp_path):
    out = tmp_path / "qr.png"
    qr_bridge.encode_payload_png(PAYLOAD, str(out))
    data = out.read_bytes()
    assert data.startswith(b"\x89PNG")


def test_decode_image_bytes_invalide():
    assert qr_bridge.decode_image_bytes(b"pas une image") is None
    assert qr_bridge.decode_image_bytes(b"") is None


def test_aller_retour_qr(tmp_path):
    if not qr_bridge.has_decoder():
        import pytest
        pytest.skip("décodeur QR indisponible sur cette machine")
    out = tmp_path / "qr.png"
    qr_bridge.encode_payload_png(PAYLOAD, str(out))
    restored = qr_bridge.decode_image_bytes(out.read_bytes())
    assert restored == PAYLOAD
    assert qr_bridge.decode_image_file(str(out)) == PAYLOAD
