"""The customer work-items route returns every linked item; the SDK applies the filters."""

from unittest.mock import MagicMock

from plane import PlaneClient

LINKED = [
    {"id": "item-1", "name": "Login page", "sequence_id": 12, "project_identifier": "WEB"},
    {"id": "item-2", "name": "Invoice export", "sequence_id": 7, "project_identifier": "ERP"},
    {"id": "item-3", "name": "Logout button", "sequence_id": 31, "project_identifier": "WEB"},
]


def _json(body: object) -> MagicMock:
    response = MagicMock()
    response.status_code = 200
    response.content = b"[]"
    response.headers = {"content-type": "application/json"}
    response.json.return_value = body
    return response


def _client(*bodies: object) -> tuple[PlaneClient, MagicMock]:
    client = PlaneClient(api_key="test", base_url="https://plane.example")
    get = MagicMock(side_effect=[_json(body) for body in bodies])
    client.customers.work_items.session.get = get
    return client, get


def test_list_without_filters_returns_every_linked_item():
    client, get = _client(LINKED)

    items = client.customers.work_items.list("rodium", "cust-1")

    assert [item.id for item in items] == ["item-1", "item-2", "item-3"]
    assert get.call_count == 1
    assert get.call_args.args[0].endswith("/workspaces/rodium/customers/cust-1/work-items/")


def test_list_keeps_only_the_items_linked_through_the_request():
    request = {"id": "req-1", "name": "Portal", "work_item_ids": ["item-3", "item-9"]}
    client, get = _client(LINKED, request)

    items = client.customers.work_items.list("rodium", "cust-1", customer_request_id="req-1")

    assert [item.id for item in items] == ["item-3"]
    assert (
        get.call_args_list[1]
        .args[0]
        .endswith("/workspaces/rodium/customers/cust-1/requests/req-1/")
    )


def test_list_with_a_request_that_has_no_links_returns_nothing():
    request = {"id": "req-1", "name": "Portal", "work_item_ids": []}
    client, _ = _client(LINKED, request)

    assert client.customers.work_items.list("rodium", "cust-1", customer_request_id="req-1") == []


def test_list_search_matches_name_sequence_and_identifier():
    client, _ = _client(LINKED, LINKED, LINKED)
    work_items = client.customers.work_items

    assert [i.id for i in work_items.list("rodium", "cust-1", search="log")] == ["item-1", "item-3"]
    assert [i.id for i in work_items.list("rodium", "cust-1", search="erp")] == ["item-2"]
    assert [i.id for i in work_items.list("rodium", "cust-1", search="WEB-31")] == ["item-3"]
