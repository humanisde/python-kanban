"""Regression tests verifying core Kanban board functionality"""


def test_index_serves_board(client):
    """GET / should serve the Kanban HTML page"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Kanban board' in response.data


def test_get_default_columns(client):
    """GET /columns should return the default board columns"""
    response = client.get('/columns')
    assert response.status_code == 200
    assert response.get_json() == ['To Do', 'Doing', 'Done']


def test_initial_cards_empty(client):
    """GET /cards should initially return an empty list"""
    response = client.get('/cards')
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_and_list_card(client):
    """POST /card with valid data should persist and return in GET /cards"""
    response = client.post(
        '/card',
        data={'text': 'Write unit tests', 'column': 'To Do', 'color': '#a2f7a8'},
    )
    assert response.status_code == 200
    assert b'Success' in response.data

    cards = client.get('/cards').get_json()
    assert len(cards) == 1
    assert cards[0]['text'] == 'Write unit tests'
    assert cards[0]['column'] == 'To Do'
    assert cards[0]['color'] == '#a2f7a8'
    assert cards[0]['archived'] is False


def test_update_card_fields_and_archive(client):
    """PUT /card/<id> should update text, column, color, and archived flag"""
    client.post(
        '/card',
        data={'text': 'Initial task', 'column': 'To Do', 'color': '#a2f7a8'},
    )
    card_id = client.get('/cards').get_json()[0]['id']

    update_resp = client.put(
        f'/card/{card_id}',
        json={
            'text': 'Updated task',
            'column': 'Doing',
            'color': '#ffaa00',
            'archived': True,
        },
    )
    assert update_resp.status_code == 200

    card = client.get('/cards').get_json()[0]
    assert card['text'] == 'Updated task'
    assert card['column'] == 'Doing'
    assert card['color'] == '#ffaa00'
    assert card['archived'] is True


def test_reorder_cards_start_and_end(client):
    """POST /card/reorder should move cards to the start ('all') and end (null)"""
    client.post('/card', data={'text': 'First card', 'column': 'To Do'})
    client.post('/card', data={'text': 'Second card', 'column': 'To Do'})

    initial_cards = client.get('/cards').get_json()
    first_id = initial_cards[0]['id']
    second_id = initial_cards[1]['id']

    move_start = client.post(
        '/card/reorder',
        json={'card': second_id, 'before': 'all'},
    )
    assert move_start.status_code == 200
    reordered = [c['id'] for c in client.get('/cards').get_json()]
    assert reordered == [second_id, first_id]

    move_end = client.post(
        '/card/reorder',
        json={'card': second_id, 'before': None},
    )
    assert move_end.status_code == 200
    reordered_end = [c['id'] for c in client.get('/cards').get_json()]
    assert reordered_end == [first_id, second_id]


def test_delete_existing_card(client):
    """DELETE /card/<id> should remove the specified card"""
    client.post('/card', data={'text': 'Temporary task', 'column': 'To Do'})
    card_id = client.get('/cards').get_json()[0]['id']

    delete_resp = client.delete(f'/card/{card_id}')
    assert delete_resp.status_code == 200
    assert client.get('/cards').get_json() == []
