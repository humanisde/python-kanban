"""Card model and controller"""

import re
from datetime import datetime, timezone
from database import db

DEFAULT_COLUMNS = ('To Do', 'Doing', 'Done')
DEFAULT_COLOR = '#dddddd'
HEX_COLOR_PATTERN = re.compile(r'^#[0-9a-fA-F]{6}$')
MAX_CARD_TEXT_LENGTH = 120


def _validate_text(text):
    """Validate and normalize card text"""
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Card text cannot be empty.')
    cleaned = text.strip()
    if len(cleaned) > MAX_CARD_TEXT_LENGTH:
        raise ValueError(
            f'Card text cannot exceed {MAX_CARD_TEXT_LENGTH} characters.'
        )
    return cleaned


def _validate_column(column, valid_columns):
    """Validate that the column exists in allowed columns"""
    if not isinstance(column, str) or column not in valid_columns:
        raise ValueError(f"Invalid column name: '{column}'.")
    return column


def _validate_color(color):
    """Validate hex color in #RRGGBB format"""
    if not isinstance(color, str) or not HEX_COLOR_PATTERN.fullmatch(color):
        raise ValueError('Color must be in #RRGGBB format.')
    return color


def _validate_card_id(card_id, field_name='card_id'):
    """Validate that a card ID is a positive integer"""
    if isinstance(card_id, bool) or not isinstance(card_id, int) or card_id <= 0:
        raise ValueError(f"Field '{field_name}' must be a positive integer.")
    return card_id


class Card(db.Model): # pylint: disable=too-few-public-methods
    """SQLAlchemy card class"""
    id = db.Column(db.Integer, primary_key=True) # pylint: disable=C0103
    text = db.Column(db.String(120))
    column = db.Column(db.String(120), default='To Do')
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    modified = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    archived = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)

    def __repr__(self):
        """Return a string representation of a card"""
        return '<Card (%d): %s>' % (self.id, self.text)

    def json(self):
        """Return a JSON representation of a card"""
        return {
            'id': self.id,
            'text': self.text,
            'column': self.column,
            'color': self.color,
            'modified': self.modified.replace(tzinfo=timezone.utc).isoformat(),
            'archived': self.archived,
        }


def all_cards():
    """Return JSON for all cards, sorted by the order_by attribute"""
    return [
        card.json()
        for card in Card.query.order_by(Card.sort_order.asc(), Card.id.asc()).all()
    ]


def create_card(text, column='To Do', color=None, columns=None, **kwargs):
    """Create a new card with input validation"""
    valid_columns = columns if columns is not None else DEFAULT_COLUMNS

    cleaned_text = _validate_text(text)
    validated_column = _validate_column(column, valid_columns)
    validated_color = DEFAULT_COLOR if color is None else _validate_color(color)

    if 'archived' in kwargs and not isinstance(kwargs['archived'], bool):
        raise ValueError("Field 'archived' must be a boolean.")

    card = Card(
        text=cleaned_text,
        column=validated_column,
        color=validated_color,
        **kwargs,
    )
    db.session.add(card)
    db.session.commit()
    return card


def delete_card(card_id):
    """Delete a card by ID"""
    _validate_card_id(card_id)
    card = db.session.get(Card, card_id)
    if card is None:
        raise LookupError(f'Card {card_id} not found.')

    db.session.delete(card)
    db.session.commit()


def order_cards(data):
    """Reposition a specified card"""
    if not isinstance(data, dict):
        raise ValueError('Reorder payload must be a JSON object.')
    if 'card' not in data or data['card'] is None:
        raise ValueError("Missing required field: 'card'.")

    card_id = _validate_card_id(data['card'], field_name='card')
    before_id = data.get('before', 'all')

    if before_id is not None and before_id != 'all':
        _validate_card_id(before_id, field_name='before')

    cards = Card.query.order_by(Card.sort_order.asc(), Card.id.asc()).all()
    card = next((item for item in cards if item.id == card_id), None)
    if card is None:
        raise LookupError(f'Card {card_id} not found.')

    if before_id == card_id:
        return

    if before_id is None:
        # move to end
        cards.append(cards.pop(cards.index(card)))
    elif before_id == 'all':
        # move to start
        cards.insert(0, cards.pop(cards.index(card)))
    else:
        before_card = next((item for item in cards if item.id == before_id), None)
        if before_card is None:
            raise LookupError(f'Target card {before_id} not found.')
        moving_card = cards.pop(cards.index(card))
        new_index = cards.index(before_card)
        cards.insert(new_index, moving_card)

    for i, item in enumerate(cards):
        item.sort_order = i

    db.session.commit()


def update_card(card_id, json, columns):
    """Update an existing card after validating all fields"""
    _validate_card_id(card_id)
    if not isinstance(json, dict) or not json:
        raise ValueError('Update payload must be a non-empty JSON object.')

    card = db.session.get(Card, card_id)
    if card is None:
        raise LookupError(f'Card {card_id} not found.')

    valid_columns = columns if columns is not None else DEFAULT_COLUMNS
    updates = {}

    if 'text' in json:
        updates['text'] = _validate_text(json['text'])

    if 'color' in json:
        updates['color'] = _validate_color(json['color'])

    if 'column' in json:
        updates['column'] = _validate_column(json['column'], valid_columns)

    if 'archived' in json:
        if not isinstance(json['archived'], bool):
            raise ValueError("Field 'archived' must be a boolean.")
        updates['archived'] = json['archived']

    if updates:
        for field, value in updates.items():
            setattr(card, field, value)
        card.modified = datetime.now(timezone.utc)
        db.session.commit()

    return card
