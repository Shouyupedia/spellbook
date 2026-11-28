from invoicer.io_csv import load_items


def test_load_items_reads_rows(tmp_path):
    path = tmp_path / "items.csv"
    path.write_text("description,quantity,unit_price\nwidget,2,5.00\n", encoding="utf-8")
    [item] = load_items(path)
    assert (item.description, item.quantity, item.unit_price) == ("widget", 2, 5.0)
