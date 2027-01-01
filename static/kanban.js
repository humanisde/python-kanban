/* eslint-env es6 */
/* global Vue */

/* eslint indent: ["error", 2] */
/* exported app, dragstart_handler, dragover_handler,
 dragleave_handler, drop_handler */
/* eslint quote-props: ["error", "as-needed"] */
/* eslint func-names: ["error", "never"] */
/* eslint id-length: ["error", { "exceptions": ["i"] }] */
/* eslint no-magic-numbers: ["error", { "ignore": [0, 1] }] */

const MAX_CARD_TEXT_LENGTH = 120;
const RADIX_DECIMAL = 10;

window.app = new Vue({
  data: {
    cards: [],
    columns: [],
    edit_card: null,
    error_message: "",
    show_archived_cards: false,
    show_card_ids: false,
    show_card_timestamps: false
  },
  el: "#kanban",
  methods: {
    clear_error: function () {
      this.error_message = "";
    },
    show_error: function (message) {
      this.error_message = message || "An unexpected error occurred.";
    },
    validate_card_text: function (text) {
      let cleaned = typeof text === "string" ? text.trim() : "";

      if (cleaned.length === 0) {
        return "Card text cannot be empty.";
      }
      if (cleaned.length > MAX_CARD_TEXT_LENGTH) {
        return "Card text cannot exceed " + MAX_CARD_TEXT_LENGTH + " characters.";
      }
      return null;
    },
    handle_response: function (response) {
      if (response.ok) {
        return response;
      }
      return response.text().then(function (body_text) {
        let message = "Request failed (HTTP " + response.status + ").";

        try {
          let parsed = JSON.parse(body_text);

          if (parsed && parsed.error) {
            message = parsed.error;
          }
        } catch (err) {
          if (body_text && body_text.trim().length > 0 && body_text.indexOf("<") === -1) {
            message = body_text.trim();
          }
        }
        throw new Error(message);
      });
    },
    cancel_card_edit: function () {
      this.edit_card = null;
    },
    complete_card_edit: function (card_id) {
      if (this.edit_card) {
        let new_text = this.$refs.card_edit_text.value;
        let text_error = this.validate_card_text(new_text);

        if (text_error) {
          this.show_error(text_error);
          return;
        }
        this.clear_error();
        this.edit_card.text = new_text.trim();
        this.edit_card.color = this.$refs.card_edit_color.value;
        this.edit_card.archived = this.$refs.card_edit_archive.checked;
        this.update_card(card_id);
        this.edit_card = null;
      }
    },
    create_card: function (ev) {
      let vue_app = this;
      let form = ev.target;
      let form_color = form.color.value;
      let text_error = this.validate_card_text(form.text.value);

      if (text_error) {
        this.show_error(text_error);
        return;
      }
      this.clear_error();
      fetch(form.action, {
        method: "POST",
        body: new FormData(form)
      })
        .then(function (response) {
          return vue_app.handle_response(response);
        })
        .then(function () {
          vue_app.refresh_cards();
          form.reset();
          vue_app.$refs.new_card_color.value = form_color;
        })
        .catch(function (err) {
          vue_app.show_error(err.message);
        });
    },
    delete_card: function (card_id) {
      let vue_app = this;

      if (window.confirm("Delete card?")) {
        this.clear_error();
        fetch("card/" + card_id, {
          method: "DELETE"
        })
          .then(function (response) {
            return vue_app.handle_response(response);
          })
          .then(function () {
            for (let i = 0; i < vue_app.cards.length; i += 1) {
              if (vue_app.cards[i].id === card_id) {
                vue_app.edit_card = null;
                vue_app.cards.splice(i, 1);

                return;
              }
            }
          })
          .catch(function (err) {
            vue_app.show_error(err.message);
            vue_app.refresh_cards();
          });
      }
    },
    get_card: function (id) {
      let target = id;

      if (typeof target === "string") {
        if (target.indexOf("card") !== 0) {
          return null;
        }
        target = parseInt(target.replace("card", ""), RADIX_DECIMAL);
      }
      if (typeof target !== "number" || isNaN(target)) {
        return null;
      }
      for (let i = 0; i < this.cards.length; i += 1) {
        if (this.cards[i].id === target) {
          return this.cards[i];
        }
      }
      return null;
    },
    handle_card_edit_click: function (ev) {
      if (ev.target === this.$refs.card_edit_container) {
        this.edit_card = null;
      }
    },
    refresh_cards: function () {
      let vue_app = this;

      fetch("cards")
        .then(function (response) {
          return vue_app.handle_response(response);
        })
        .then(function (response) {
          return response.json();
        })
        .then(function (response) {
          vue_app.cards = response;
        })
        .catch(function (err) {
          vue_app.show_error("Failed to load cards: " + err.message);
        });
    },
    refresh_columns: function () {
      let vue_app = this;

      fetch("columns")
        .then(function (response) {
          return vue_app.handle_response(response);
        })
        .then(function (response) {
          return response.json();
        })
        .then(function (response) {
          vue_app.columns = response;
          document.documentElement.style.setProperty(
            "--kanban-columns",
            vue_app.columns.length
          );
        })
        .catch(function (err) {
          vue_app.show_error("Failed to load columns: " + err.message);
        });
    },
    start_card_edit: function (card_id) {
      this.edit_card = this.get_card(card_id);
      if (!this.edit_card) {
        this.show_error("Selected card could not be found.");
        return;
      }

      let vue_app = this;

      Vue.nextTick(function () {
        vue_app.$refs.card_edit_text.value = vue_app.edit_card.text;
        vue_app.$refs.card_edit_text.focus();
        vue_app.$refs.card_edit_text.select();
      });
    },
    update_card: function (id) {
      let vue_app = this;
      let card = this.get_card(id);

      if (!card) {
        this.show_error("Card not found.");
        return Promise.resolve();
      }
      return fetch("card/" + card.id, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: card.text,
          column: card.column,
          color: card.color,
          archived: card.archived
        })
      })
        .then(function (response) {
          return vue_app.handle_response(response);
        })
        .catch(function (err) {
          vue_app.show_error(err.message);
          vue_app.refresh_cards();
        });
    },
    update_card_color: function (card_id, ev) {
      let card = this.get_card(card_id);

      if (!card) {
        this.show_error("Card not found.");
        return;
      }
      card.color = ev.target.value;
      this.update_card(card_id);
    },
    init: function () {
      this.refresh_columns();
      this.refresh_cards();
      this.$refs.new_card_color.value = getComputedStyle(document.documentElement)
        .getPropertyValue("--default-card-color")
        .replace(/ /g, "");
    }
  }
});

function find_section_container (element) {
  let container = element;

  while (container && container.tagName !== "SECTION") {
    container = container.parentElement;
  }
  return container;
}

function dragstart_handler (ev) {
  // Add the target element's id to the data transfer object
  ev.dataTransfer.setData("text/plain", ev.target.id);
  ev.dropEffect = "move";
}

function dragover_handler (ev) {
  ev.preventDefault();
  // Set the dropEffect to move
  ev.dataTransfer.dropEffect = "move";

  let container = find_section_container(ev.target);

  if (container && !container.classList.contains("drop-target")) {
    container.classList.add("drop-target");
  }
}

function dragleave_handler (ev) {
  let container = find_section_container(ev.target);

  if (container) {
    container.classList.remove("drop-target");
  }
}

function drop_handler (ev) {
  ev.preventDefault();

  let container = find_section_container(ev.target);

  if (container) {
    container.classList.remove("drop-target");
  } else {
    return;
  }

  let raw_card_id = ev.dataTransfer.getData("text/plain") || ev.dataTransfer.getData("text");
  let card = window.app.get_card(raw_card_id);

  if (!card) {
    window.app.show_error("Invalid card drop ignored.");
    return;
  }

  let new_col = container.getElementsByTagName("h2")[0].textContent;
  let column_cards = container.getElementsByTagName("li");
  let moving_down = false;
  let before_id = null;

  for (let i = 0; i < column_cards.length; i += 1) {
    if (parseInt(column_cards[i].id.replace("card", ""), RADIX_DECIMAL) === card.id) {
      moving_down = true;
    }

    let event_absolute_y = ev.y + document.documentElement.scrollTop;

    // Mouse above list
    if (column_cards[i].offsetTop > event_absolute_y) {
      before_id = "all";
      break;
    // On list item
    } else if (i < (column_cards.length - 1) && event_absolute_y <= column_cards[i + 1].offsetTop) {
      if (moving_down) {
        before_id = parseInt(column_cards[i + 1].id.replace("card", ""), RADIX_DECIMAL);
      } else {
        before_id = parseInt(column_cards[i].id.replace("card", ""), RADIX_DECIMAL);
      }
      break;
    } else if (i === (column_cards.length - 1)) {
      // On last list item
      if (event_absolute_y < column_cards[i].offsetTop + (column_cards[i].offsetHeight) && card.column !== new_col) {
        before_id = parseInt(column_cards[i].id.replace("card", ""), RADIX_DECIMAL);
      // Past the end
      } else {
        before_id = null;
      }
    }
  }

  window.app.clear_error();

  if (column_cards.length > 0 && card.id !== before_id) {
    fetch("card/reorder", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ before: before_id, card: card.id })
    })
      .then(function (response) {
        return window.app.handle_response(response);
      })
      .then(function () {
        window.app.refresh_cards();
      })
      .catch(function (err) {
        window.app.show_error(err.message);
        window.app.refresh_cards();
      });
  }
  if (card.column !== new_col) {
    card.column = new_col;
    window.app.update_card(card.id);
  }
}

document.addEventListener("DOMContentLoaded", function () {
  window.app.init();
});
