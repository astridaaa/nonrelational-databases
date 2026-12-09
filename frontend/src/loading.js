export function load_while_shown(send_request, on_answer, on_error) {
  let is_ignored = false;
  send_request()
    .then((answer) => {
      if (!is_ignored) {
        on_answer(answer);
      }
    })
    .catch((error) => {
      if (!is_ignored) {
        on_error(error);
      }
    });
  return () => {
    is_ignored = true;
  };
}

export function load_into_state(send_request, set_answer, set_error_message) {
  const show_answer = (answer) => {
    set_error_message("");
    set_answer(answer);
  };
  return load_while_shown(send_request, show_answer, (error) => set_error_message(error.message));
}

export function show_page_or_go_back(answer, set_answer, set_page) {
  if (answer.items.length === 0 && answer.page > 1) {
    set_page(answer.page - 1);
    return;
  }
  set_answer(answer);
}
