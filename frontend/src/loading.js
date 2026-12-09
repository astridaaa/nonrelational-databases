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
