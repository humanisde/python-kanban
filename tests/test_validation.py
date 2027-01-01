"""Validation and error-handling tests for Issue #1 (API) and Issue #2 (Model)"""

import pytest
import cards


# --- API Layer Validation Tests (Issue #1) ---

def test_api_create_card_rejects_empty_text(client):
    """POST /card with empty text should return 400 with JSON error"""
    resp = client.post('/card', data={'text': '', 'column': 'To Do'})
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_create_card_rejects_whitespace_text(client):
    """POST /card with whitespace-only text should return 400"""
    resp = client.post('/card', data={'text': '   ', 'column': 'To Do'})
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_create_card_rejects_overlong_text(client):
    """POST /card with text exceeding 120 characters should return 400"""
    resp = client.post('/card', data={'text': 'a' * 121, 'column': 'To Do'})
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_create_card_rejects_invalid_column(client):
    """POST /card with an unknown column name should return 400"""
    resp = client.post('/card', data={'text': 'Valid', 'column': 'UnknownCol'})
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_create_card_rejects_invalid_color(client):
    """POST /card with non-#RRGGBB color should return 400"""
    resp = client.post(
        '/card',
        data={'text': 'Valid', 'column': 'To Do', 'color': 'not-a-hex'},
    )
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_update_missing_card_returns_404(client):
    """PUT /card/<id> for a non-existent card should return 404"""
    resp = client.put('/card/9999', json={'text': 'Ghost card'})
    assert resp.status_code == 404
    assert 'error' in resp.get_json()


def test_api_update_card_rejects_empty_payload(client):
    """PUT /card/<id> with empty JSON object should return 400"""
    client.post('/card', data={'text': 'Valid card', 'column': 'To Do'})
    card_id = client.get('/cards').get_json()[0]['id']

    resp = client.put(f'/card/{card_id}', json={})
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_update_card_rejects_invalid_column_and_color(client):
    """PUT /card/<id> should return 400 for invalid column or color"""
    client.post('/card', data={'text': 'Valid card', 'column': 'To Do'})
    card_id = client.get('/cards').get_json()[0]['id']

    bad_col = client.put(f'/card/{card_id}', json={'column': 'NonExistent'})
    assert bad_col.status_code == 400

    bad_color = client.put(f'/card/{card_id}', json={'color': '123456'})
    assert bad_color.status_code == 400


def test_api_delete_missing_card_returns_404(client):
    """DELETE /card/<id> for a non-existent card should return 404"""
    resp = client.delete('/card/9999')
    assert resp.status_code == 404
    assert 'error' in resp.get_json()


def test_api_reorder_missing_card_field_returns_400(client):
    """POST /card/reorder with empty JSON should return 400"""
    resp = client.post('/card/reorder', json={})
    assert resp.status_code == 400
    assert 'error' in resp.get_json()


def test_api_reorder_nonexistent_card_returns_404(client):
    """POST /card/reorder with unknown card ID should return 404"""
    resp = client.post('/card/reorder', json={'card': 9999, 'before': 'all'})
    assert resp.status_code == 404
    assert 'error' in resp.get_json()


# --- Model Layer Validation Tests (Issue #2) ---

def test_model_create_card_rejects_empty_and_overlong_text(app):
    """cards.create_card should raise ValueError for empty or >120 char text"""
    with app.app_context():
        with pytest.raises(ValueError):
            cards.create_card('')
        with pytest.raises(ValueError):
            cards.create_card('   ')
        with pytest.raises(ValueError):
            cards.create_card('x' * 121)


def test_model_create_card_rejects_invalid_column_and_color(app):
    """cards.create_card should raise ValueError for invalid column or color"""
    with app.app_context():
        with pytest.raises(ValueError):
            cards.create_card('Valid', column='InvalidColumn')
        with pytest.raises(ValueError):
            cards.create_card('Valid', color='blue')


def test_model_delete_and_update_missing_card_raise_lookup_error(app):
    """cards.delete_card and cards.update_card should raise LookupError for missing IDs"""
    with app.app_context():
        with pytest.raises(LookupError):
            cards.delete_card(9999)
        with pytest.raises(LookupError):
            cards.update_card(9999, {'text': 'Nope'}, ['To Do', 'Doing', 'Done'])


def test_model_order_cards_validates_payload_and_ids(app):
    """cards.order_cards should raise ValueError on missing 'card' and LookupError on unknown ID"""
    with app.app_context():
        with pytest.raises(ValueError):
            cards.order_cards({})
        with pytest.raises(LookupError):
            cards.order_cards({'card': 9999, 'before': 'all'})
