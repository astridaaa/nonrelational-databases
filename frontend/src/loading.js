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
