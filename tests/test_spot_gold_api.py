"""SpotGoldAPI 단위 테스트 — 금현물(Spot Gold) TR 구현 검증."""

from unittest.mock import Mock

import pytest

from pykiwoom_rest.spot_gold_api import SpotGoldAPI

GOLD_CODE = "M04020000"


@pytest.fixture
def gold_api():
    api = SpotGoldAPI(appkey="key", appsecret="secret", account_no="12345678")
    api.make_tr_request = Mock(return_value={"return_code": 0})
    return api


# 매핑된 모든 TR 코드가 spot-gold-tr 목록에 포함되어 있는지 검증
SPOT_GOLD_TR = {
    "kt50020",
    "kt50021",
    "kt50030",
    "kt50031",
    "kt50032",
    "kt50075",
    "ka52301",
    "ka50010",
    "ka50012",
    "ka50087",
    "ka50100",
    "ka50101",
    "kt50000",
    "kt50001",
    "kt50002",
    "kt50003",
    "ka50079",
    "ka50080",
    "ka50081",
    "ka50082",
    "ka50083",
    "ka50091",
    "ka50092",
}


def test_tr_codes_cover_all_spot_gold_tr():
    assert set(SpotGoldAPI.TR_CODES.values()) == SPOT_GOLD_TR
    assert len(SpotGoldAPI.TR_CODES) == 23


def test_tr_codes_values_unique():
    values = list(SpotGoldAPI.TR_CODES.values())
    assert len(values) == len(set(values))


@pytest.mark.parametrize(
    "method_name, tr_code_key, tr_code, endpoint",
    [
        ("buy_gold", "gold_buy", "kt50000", "order"),
        ("sell_gold", "gold_sell", "kt50001", "order"),
        ("modify_gold_order", "gold_modify", "kt50002", "order"),
        ("cancel_gold_order", "gold_cancel", "kt50003", "order"),
        ("get_gold_balance", "gold_balance", "kt50020", "account"),
        ("get_gold_deposit", "gold_deposit", "kt50021", "account"),
        ("get_gold_order_execution_all", "gold_order_execution_all", "kt50030", "account"),
        ("get_gold_order_execution", "gold_order_execution", "kt50031", "account"),
        ("get_gold_trade_history", "gold_trade_history", "kt50032", "account"),
        ("get_gold_unfilled", "gold_unfilled", "kt50075", "account"),
        ("get_gold_conclusion_trend", "gold_conclusion_trend", "ka50010", "market_condition"),
        ("get_gold_daily_trend", "gold_daily_trend", "ka50012", "market_condition"),
        ("get_gold_expected_execution", "gold_expected_execution", "ka50087", "market_condition"),
        ("get_gold_market_price", "gold_market_price", "ka50100", "market_condition"),
        ("get_gold_orderbook", "gold_orderbook", "ka50101", "market_condition"),
        ("get_gold_investor_status", "gold_investor_status", "ka52301", "foreign_institution"),
        ("get_gold_tick_chart", "gold_tick_chart", "ka50079", "chart"),
        ("get_gold_minute_chart", "gold_minute_chart", "ka50080", "chart"),
        ("get_gold_daily_chart", "gold_daily_chart", "ka50081", "chart"),
        ("get_gold_weekly_chart", "gold_weekly_chart", "ka50082", "chart"),
        ("get_gold_monthly_chart", "gold_monthly_chart", "ka50083", "chart"),
        ("get_gold_intraday_tick_chart", "gold_intraday_tick_chart", "ka50091", "chart"),
        ("get_gold_intraday_minute_chart", "gold_intraday_minute_chart", "ka50092", "chart"),
    ],
)
def test_method_tr_code_and_endpoint_mapping(gold_api, method_name, tr_code_key, tr_code, endpoint):
    assert SpotGoldAPI.TR_CODES[tr_code_key] == tr_code
    # ENDPOINTS 키가 존재하는지 확인
    assert endpoint in SpotGoldAPI.ENDPOINTS


def test_buy_gold_sends_order_params(gold_api):
    result = gold_api.buy_gold(GOLD_CODE, 1, 160000, trade_type="00")
    assert result == {"return_code": 0}
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50000"
    assert call.kwargs["endpoint"] == "order"
    assert call.kwargs["data"] == {
        "stk_cd": GOLD_CODE,
        "ord_qty": "1",
        "ord_uv": "160000",
        "trde_tp": "00",
    }


def test_sell_gold_sells_with_trade_type(gold_api):
    gold_api.sell_gold(GOLD_CODE, 2, 160000, trade_type="10")
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50001"
    assert call.kwargs["data"]["ord_qty"] == "2"
    assert call.kwargs["data"]["trde_tp"] == "10"


def test_modify_gold_order_sends_modify_params(gold_api):
    gold_api.modify_gold_order(GOLD_CODE, "0000012", 1, 150000)
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50002"
    assert call.kwargs["data"]["orig_ord_no"] == "0000012"
    assert call.kwargs["data"]["mdfy_qty"] == "1"
    assert call.kwargs["data"]["mdfy_uv"] == "150000"


def test_cancel_gold_order_sends_cancel_params(gold_api):
    gold_api.cancel_gold_order(GOLD_CODE, "0000014", 1)
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50003"
    assert call.kwargs["data"]["cncl_qty"] == "1"


def test_get_gold_balance_and_deposit_send_account(gold_api):
    gold_api.get_gold_balance()
    assert gold_api.make_tr_request.call_args.kwargs["data"] == {"acnt_no": "12345678"}
    assert gold_api.make_tr_request.call_args.kwargs["endpoint"] == "account"

    gold_api.get_gold_deposit()
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "kt50021"


def test_get_gold_order_execution_all_builds_params(gold_api):
    gold_api.get_gold_order_execution_all(
        "20250821",
        query_type="1",
        market_deal_type="5",
        stock_bond_type="0",
        sell_buy_type="0",
        stock_code=GOLD_CODE,
        from_order_no="",
        domestic_exchange_type="KRX",
    )
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50030"
    assert call.kwargs["endpoint"] == "account"
    assert call.kwargs["data"]["ord_dt"] == "20250821"
    assert call.kwargs["data"]["slby_tp"] == "0"
    assert call.kwargs["data"]["dmst_stex_tp"] == "KRX"


def test_get_gold_order_execution_builds_params(gold_api):
    gold_api.get_gold_order_execution(
        "20250821",
        query_type="3",
        stock_bond_type="1",
        sell_buy_type="2",
        stock_code="",
        from_order_no="",
        domestic_exchange_type="%",
    )
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50031"
    assert call.kwargs["data"]["qry_tp"] == "3"
    assert call.kwargs["data"]["sell_tp"] == "2"
    assert call.kwargs["data"]["dmst_stex_tp"] == "%"


def test_get_gold_trade_history_builds_params(gold_api):
    gold_api.get_gold_trade_history("20250819", "20250820", history_type="3", stock_code="")
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50032"
    assert call.kwargs["data"]["strt_dt"] == "20250819"
    assert call.kwargs["data"]["end_dt"] == "20250820"
    assert call.kwargs["data"]["tp"] == "3"


def test_get_gold_unfilled_builds_params(gold_api):
    gold_api.get_gold_unfilled("20250821", query_type="2", domestic_exchange_type="NXT")
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "kt50075"
    assert call.kwargs["data"]["qry_tp"] == "2"
    assert call.kwargs["data"]["dmst_stex_tp"] == "NXT"


def test_market_price_methods_send_stock_code(gold_api):
    gold_api.get_gold_conclusion_trend(GOLD_CODE)
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "ka50010"
    assert gold_api.make_tr_request.call_args.kwargs["data"] == {"stk_cd": GOLD_CODE}

    gold_api.get_gold_expected_execution(GOLD_CODE)
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "ka50087"

    gold_api.get_gold_market_price(GOLD_CODE)
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "ka50100"


def test_get_gold_daily_trend_optional_base_date(gold_api):
    gold_api.get_gold_daily_trend(GOLD_CODE, base_date="20250820")
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "ka50012"
    assert call.kwargs["data"]["base_dt"] == "20250820"

    gold_api.get_gold_daily_trend(GOLD_CODE)
    assert "base_dt" not in gold_api.make_tr_request.call_args.kwargs["data"]


def test_get_gold_orderbook_sends_tick_scope(gold_api):
    gold_api.get_gold_orderbook(GOLD_CODE, tick_scope="30")
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "ka50101"
    assert call.kwargs["data"]["tic_scope"] == "30"


def test_get_gold_investor_status_send_account(gold_api):
    gold_api.get_gold_investor_status()
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "ka52301"
    assert call.kwargs["endpoint"] == "foreign_institution"
    assert call.kwargs["data"]["acnt_no"] == "12345678"


def test_gold_chart_methods_send_chart_params(gold_api):
    gold_api.get_gold_tick_chart(GOLD_CODE, tick_scope="5", upd_stkpc_tp="1")
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["tr_code"] == "ka50079"
    assert call.kwargs["endpoint"] == "chart"
    assert call.kwargs["data"]["tic_scope"] == "5"
    assert call.kwargs["data"]["upd_stkpc_tp"] == "1"

    gold_api.get_gold_minute_chart(GOLD_CODE, tick_scope="60")
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "ka50080"

    gold_api.get_gold_intraday_tick_chart(GOLD_CODE, tick_scope="10")
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "ka50091"

    gold_api.get_gold_intraday_minute_chart(GOLD_CODE, tick_scope="15")
    assert gold_api.make_tr_request.call_args.kwargs["tr_code"] == "ka50092"


@pytest.mark.parametrize(
    "method, kwargs",
    [
        ("get_gold_daily_chart", {"stock_code": GOLD_CODE, "base_date": "20250826"}),
        ("get_gold_weekly_chart", {"stock_code": GOLD_CODE, "base_date": "20250826"}),
        ("get_gold_monthly_chart", {"stock_code": GOLD_CODE, "base_date": "20250826"}),
    ],
)
def test_gold_date_charts_optional_base_date(gold_api, method, kwargs):
    getattr(gold_api, method)(**kwargs)
    call = gold_api.make_tr_request.call_args
    assert call.kwargs["data"]["base_dt"] == "20250826"

    getattr(gold_api, method)(stock_code=GOLD_CODE)
    assert "base_dt" not in gold_api.make_tr_request.call_args.kwargs["data"]


# ── 검증(Validation) 실패 케이스 ──


def test_buy_gold_requires_account_no():
    api = SpotGoldAPI(appkey="key", appsecret="secret", account_no="12345678")
    api.make_tr_request = Mock(return_value={})
    api.account_no = None  # 런타임에 account_no 가 사라진 상황 시뮬레이션
    with pytest.raises(ValueError, match="account_no is required"):
        api.buy_gold(GOLD_CODE, 1, 160000)


def test_buy_gold_rejects_non_positive_quantity(gold_api):
    with pytest.raises(ValueError, match="quantity"):
        gold_api.buy_gold(GOLD_CODE, 0, 160000)


def test_buy_gold_rejects_negative_price(gold_api):
    with pytest.raises(ValueError, match="price"):
        gold_api.buy_gold(GOLD_CODE, 1, -1)


def test_buy_gold_rejects_invalid_trade_type(gold_api):
    with pytest.raises(ValueError, match="trade_type"):
        gold_api.buy_gold(GOLD_CODE, 1, 160000, trade_type="99")


def test_normalize_gold_code_rejects_empty(gold_api):
    with pytest.raises(ValueError, match="stock_code"):
        gold_api.get_gold_conclusion_trend("")


def test_validate_date_rejects_bad_format(gold_api):
    with pytest.raises(ValueError, match="order_date"):
        gold_api.get_gold_order_execution_all("2025082")


def test_validate_date_range_rejects_reversed(gold_api):
    with pytest.raises(ValueError, match="start_date"):
        gold_api.get_gold_trade_history("20250820", "20250819")


def test_get_gold_trade_history_rejects_invalid_history_type(gold_api):
    with pytest.raises(ValueError, match="history_type"):
        gold_api.get_gold_trade_history("20250819", "20250820", history_type="9")


def test_get_gold_order_execution_all_rejects_invalid_query_type(gold_api):
    with pytest.raises(ValueError, match="query_type"):
        gold_api.get_gold_order_execution_all("20250821", query_type="9")


def test_get_gold_order_execution_all_rejects_invalid_exchange(gold_api):
    with pytest.raises(ValueError, match="domestic_exchange_type"):
        gold_api.get_gold_order_execution_all("20250821", domestic_exchange_type="ABC")


def test_get_gold_unfilled_rejects_invalid_stock_bond_type(gold_api):
    with pytest.raises(ValueError, match="stock_bond_type"):
        gold_api.get_gold_unfilled("20250821", stock_bond_type="9")


def test_get_gold_orderbook_rejects_invalid_tick_scope(gold_api):
    with pytest.raises(ValueError, match="tick_scope"):
        gold_api.get_gold_orderbook(GOLD_CODE, tick_scope="7")


def test_get_gold_tick_chart_rejects_minute_scope_for_tick(gold_api):
    # 60은 분봉에만 허용, 틱 차트(ka50079)에는 허용되지 않음
    with pytest.raises(ValueError, match="tick_scope"):
        gold_api.get_gold_tick_chart(GOLD_CODE, tick_scope="60")


def test_get_gold_minute_chart_rejects_invalid_scope(gold_api):
    # 분봉(ka50080)에는 2가 허용되지 않음
    with pytest.raises(ValueError, match="tick_scope"):
        gold_api.get_gold_minute_chart(GOLD_CODE, tick_scope="2")


def test_get_gold_tick_chart_rejects_invalid_upd_stkpc_tp(gold_api):
    with pytest.raises(ValueError, match="upd_stkpc_tp"):
        gold_api.get_gold_tick_chart(GOLD_CODE, upd_stkpc_tp="2")


def test_validate_order_no_rejects_non_digit(gold_api):
    with pytest.raises(ValueError, match="order_no"):
        gold_api.modify_gold_order(GOLD_CODE, "ABC1234", 1, 150000)


def test_modify_gold_order_allows_zero_quantity(gold_api):
    # 0 입력시 잔량 전부 정정이므로 non-negative 검증 사용
    gold_api.modify_gold_order(GOLD_CODE, "0000012", 0, 150000)
    assert gold_api.make_tr_request.call_args.kwargs["data"]["mdfy_qty"] == "0"


def test_cancel_gold_order_allows_zero_quantity(gold_api):
    gold_api.cancel_gold_order(GOLD_CODE, "0000014", 0)
    assert gold_api.make_tr_request.call_args.kwargs["data"]["cncl_qty"] == "0"
