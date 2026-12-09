function count_pages(total, page_size) {
  return Math.max(1, Math.ceil(total / page_size));
}

export default function PageButtons({ page, page_size, total, on_change }) {
  const page_count = count_pages(total, page_size);
  return (
    <div className="page_buttons">
      <button type="button" className="secondary_button" disabled={page <= 1} onClick={() => on_change(page - 1)}>
        Previous
      </button>
      <span className="page_number">Page {page} of {page_count}</span>
      <button type="button" className="secondary_button" disabled={page >= page_count} onClick={() => on_change(page + 1)}>
        Next
      </button>
    </div>
  );
}
