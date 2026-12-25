import argparse
import sqlite3

import pytest
from fastapi.testclient import TestClient

import api_server
from api_client import parse_bool
from config.api_settings import APISettings
from config.settings import Settings
from database.operations import DatabaseOperations
from websocket_clients import client as client_module
from websocket_clients.orderbook_stream import OrderBookStream

ROW = (1.0, 2, "BTCUSDT", "bid", 100.0, 1.0, 3)
COUNT = "SELECT COUNT(*) FROM order_book"


def test_stream_urls_use_the_split_endpoints():
    assert "/public/ws/" in Settings.get_depth_url()
    assert "/market/ws/" in Settings.get_trades_url()


def test_stream_reconnects_after_the_server_closes_it(monkeypatch):
    connections = []
    stream = client_module.WebSocketClient("wss://example.invalid", "test")
    stream.reconnect_delay = 0

    class FakeApp:
        def __init__(self, url, on_close, **_callbacks):
            self.on_close = on_close

        def run_forever(self, **_options):
            connections.append(self)
            self.on_close(self, 1000, "bye")
            if len(connections) == 3:
                stream.running = False

    monkeypatch.setattr(client_module, "WebSocketApp", FakeApp)
    stream.running = True
    stream._run()
    assert len(connections) == 3


def test_stop_flushes_buffered_rows(database):
    stream = OrderBookStream("wss://example.invalid")
    stream.db_operations.add_to_order_book_buffer(ROW)
    stream.stop()
    assert database.execute(COUNT).fetchone()[0] == 1


def test_failed_write_keeps_rows_for_retry(database):
    operations = DatabaseOperations()
    operations.add_to_order_book_buffer(ROW)
    operations.add_to_order_book_buffer((None,) * 7)  # violates NOT NULL
    operations.flush_order_book_buffer()
    assert len(operations.order_book_buffer) == 2
    assert database.execute(COUNT).fetchone()[0] == 0  # partial batch rolled back

    operations.order_book_buffer.pop()
    operations.flush_order_book_buffer()
    assert operations.order_book_buffer == []
    assert database.execute(COUNT).fetchone()[0] == 1


@pytest.mark.parametrize("side", ["bids", "bid"])
def test_side_filter_matches_stored_rows(database: sqlite3.Connection, monkeypatch, side):
    monkeypatch.setattr(APISettings, "API_KEY", None)
    api_server.limiter.reset()
    DatabaseOperations().insert_order_book_batch([ROW])
    response = TestClient(api_server.app).get("/orderbook", params={"side": side})
    assert response.json()["total_count"] == 1


def test_parse_bool():
    assert parse_bool("False") is False
    assert parse_bool("true") is True
    with pytest.raises(argparse.ArgumentTypeError):
        parse_bool("maybe")
