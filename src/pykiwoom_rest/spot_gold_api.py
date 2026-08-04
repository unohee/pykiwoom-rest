"""
Spot Gold API Module - 금현물 관련 API 구현
작성일: 2026-08-02

키움증권 REST API의 금현물(Spot Gold) TR 코드를 구현합니다.
금현물 종목코드는 ``M04020000``(금 99.99_1kg), ``M04020100``(미니금 99.99_100g)
형태를 사용하며, 일반 주식 종목코드와 달리 거래소 접미사 로직을 적용하지 않습니다.
"""

from datetime import datetime
from typing import Any, Dict, Optional

from .kiwoom_base import KiwoomAPIBase


class SpotGoldAPI(KiwoomAPIBase):
    """금현물(Spot Gold) 관련 API 클래스

    주문, 잔고/예수금, 주문체결·거래내역·미체결 조회, 시세/호가/체결추이,
    투자자 현황, 틱/분/일/주/월봉 차트를 조회합니다.
    """

    # TR 코드 매핑
    TR_CODES = {
        # 주문 (kt50000 ~ kt50003)
        "gold_buy": "kt50000",  # 금현물 매수주문
        "gold_sell": "kt50001",  # 금현물 매도주문
        "gold_modify": "kt50002",  # 금현물 정정주문
        "gold_cancel": "kt50003",  # 금현물 취소주문
        # 계좌 (kt50020, kt50021, kt50030, kt50031, kt50032, kt50075)
        "gold_balance": "kt50020",  # 금현물 잔고확인
        "gold_deposit": "kt50021",  # 금현물 예수금
        "gold_order_execution_all": "kt50030",  # 금현물 주문체결전체조회
        "gold_order_execution": "kt50031",  # 금현물 주문체결조회
        "gold_trade_history": "kt50032",  # 금현물 거래내역조회
        "gold_unfilled": "kt50075",  # 금현물 미체결조회
        # 시세 (ka50010, ka50012, ka50087, ka50100, ka50101)
        "gold_conclusion_trend": "ka50010",  # 금현물체결추이
        "gold_daily_trend": "ka50012",  # 금현물일별추이
        "gold_expected_execution": "ka50087",  # 금현물예상체결
        "gold_market_price": "ka50100",  # 금현물 시세정보
        "gold_orderbook": "ka50101",  # 금현물 호가
        # 투자자 (ka52301)
        "gold_investor_status": "ka52301",  # 금현물투자자현황
        # 차트 (ka50079 ~ ka50083, ka50091, ka50092)
        "gold_tick_chart": "ka50079",  # 금현물틱차트조회요청
        "gold_minute_chart": "ka50080",  # 금현물분봉차트조회요청
        "gold_daily_chart": "ka50081",  # 금현물일봉차트조회요청
        "gold_weekly_chart": "ka50082",  # 금현물주봉차트조회요청
        "gold_monthly_chart": "ka50083",  # 금현물월봉차트조회요청
        "gold_intraday_tick_chart": "ka50091",  # 금현물당일틱차트조회요청
        "gold_intraday_minute_chart": "ka50092",  # 금현물당일분봉차트조회요청
    }

    # kt50000/kt50001 의 trde_tp 매매구분 허용값
    GOLD_TRADE_TYPES = {"00", "10", "20"}
    # 차트 틱범위 허용값 (틱 차트)
    GOLD_TICK_SCOPES = {"1", "3", "5", "10", "30"}
    # 분봉 차트 틱범위 허용값 (분 단위)
    GOLD_MINUTE_SCOPES = {"1", "3", "5", "10", "15", "30", "45", "60"}
    # 수정주가구분 허용값
    GOLD_UPD_TYPES = {"0", "1"}

    @staticmethod
    def _validate_date(value: Optional[str], field_name: str) -> Optional[str]:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a YYYYMMDD string")
        if len(value) != 8 or not value.isdigit():
            raise ValueError(f"{field_name} must be a YYYYMMDD string")
        try:
            datetime.strptime(value, "%Y%m%d")
        except ValueError as exc:
            raise ValueError(f"{field_name} must be a valid YYYYMMDD date") from exc
        return value

    @staticmethod
    def _validate_date_range(start_date: Optional[str], end_date: Optional[str]) -> None:
        start = SpotGoldAPI._validate_date(start_date, "start_date")
        end = SpotGoldAPI._validate_date(end_date, "end_date")
        if start and end and start > end:
            raise ValueError("start_date must be before or equal to end_date")

    @staticmethod
    def _normalize_gold_code(stock_code: str) -> str:
        """금현물 종목코드 정규화. M04020000 형태를 그대로 사용한다."""
        if not isinstance(stock_code, str) or not stock_code.strip():
            raise ValueError("stock_code must be a non-empty string")
        return stock_code.strip()

    @staticmethod
    def _validate_positive_int(value: int, field_name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ValueError(f"{field_name} must be a positive integer")

    @staticmethod
    def _validate_non_negative_int(value: int, field_name: str) -> None:
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{field_name} must be a non-negative integer")

    @staticmethod
    def _validate_code(value: str, allowed: set, field_name: str) -> str:
        if not isinstance(value, str) or value not in allowed:
            allowed_text = ", ".join(sorted(allowed))
            raise ValueError(f"{field_name} must be one of {allowed_text}")
        return value

    @staticmethod
    def _validate_order_no(order_no: str) -> str:
        if not isinstance(order_no, str) or not order_no.strip():
            raise ValueError("order_no must be a non-empty string")
        order_no = order_no.strip()
        if not order_no.isdigit():
            raise ValueError("order_no must contain only digits")
        return order_no

    def _validate_account_no(self) -> str:
        account_no = getattr(self, "account_no", None)
        if not account_no or not str(account_no).strip():
            raise ValueError("account_no is required for spot gold requests")
        return str(account_no).strip()

    # ========== 주문 (kt50000 ~ kt50003) ==========

    def buy_gold(
        self,
        stock_code: str,
        quantity: int,
        price: int,
        trade_type: str = "00",
    ) -> Dict[str, Any]:
        """금현물 매수주문 (kt50000)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            quantity: 주문수량 (1주 단위)
            price: 주문단가 (원)
            trade_type: 매매구분 ("00":보통, "10":보통(IOC), "20":보통(FOK))
        """
        self._validate_account_no()
        self._validate_positive_int(quantity, "quantity")
        self._validate_non_negative_int(price, "price")
        self._validate_code(trade_type, self.GOLD_TRADE_TYPES, "trade_type")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "ord_qty": str(quantity),
            "ord_uv": str(price),
            "trde_tp": trade_type,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_buy"], endpoint="order", data=params
        )

    def sell_gold(
        self,
        stock_code: str,
        quantity: int,
        price: int,
        trade_type: str = "00",
    ) -> Dict[str, Any]:
        """금현물 매도주문 (kt50001)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            quantity: 주문수량 (1주 단위)
            price: 주문단가 (원)
            trade_type: 매매구분 ("00":보통, "10":보통(IOC), "20":보통(FOK))
        """
        self._validate_account_no()
        self._validate_positive_int(quantity, "quantity")
        self._validate_non_negative_int(price, "price")
        self._validate_code(trade_type, self.GOLD_TRADE_TYPES, "trade_type")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "ord_qty": str(quantity),
            "ord_uv": str(price),
            "trde_tp": trade_type,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_sell"], endpoint="order", data=params
        )

    def modify_gold_order(
        self,
        stock_code: str,
        original_order_no: str,
        quantity: int,
        price: int,
    ) -> Dict[str, Any]:
        """금현물 정정주문 (kt50002)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            original_order_no: 원주문번호 (7자리)
            quantity: 정정수량 (1주 단위, 0 입력시 잔량 전부 정정)
            price: 정정단가 (원)
        """
        self._validate_account_no()
        original_order_no = self._validate_order_no(original_order_no)
        self._validate_non_negative_int(quantity, "quantity")
        self._validate_non_negative_int(price, "price")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "orig_ord_no": original_order_no,
            "mdfy_qty": str(quantity),
            "mdfy_uv": str(price),
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_modify"], endpoint="order", data=params
        )

    def cancel_gold_order(
        self,
        stock_code: str,
        original_order_no: str,
        quantity: int,
    ) -> Dict[str, Any]:
        """금현물 취소주문 (kt50003)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            original_order_no: 원주문번호 (7자리)
            quantity: 취소수량 (1주 단위, 0 입력시 잔량 전부 취소)
        """
        self._validate_account_no()
        original_order_no = self._validate_order_no(original_order_no)
        self._validate_non_negative_int(quantity, "quantity")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "orig_ord_no": original_order_no,
            "cncl_qty": str(quantity),
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_cancel"], endpoint="order", data=params
        )

    # ========== 계좌 (kt50020, kt50021, kt50030, kt50031, kt50032, kt50075) ==========

    def get_gold_balance(self) -> Dict[str, Any]:
        """금현물 잔고확인 (kt50020)"""
        params = {"acnt_no": self.account_no}
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_balance"], endpoint="account", data=params
        )

    def get_gold_deposit(self) -> Dict[str, Any]:
        """금현물 예수금 (kt50021)"""
        params = {"acnt_no": self.account_no}
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_deposit"], endpoint="account", data=params
        )

    def get_gold_order_execution_all(
        self,
        order_date: str,
        query_type: str = "1",
        market_deal_type: str = "5",
        stock_bond_type: str = "0",
        sell_buy_type: str = "0",
        stock_code: str = "",
        from_order_no: str = "",
        domestic_exchange_type: str = "%",
    ) -> Dict[str, Any]:
        """금현물 주문체결전체조회 (kt50030)

        Args:
            order_date: 주문일자 (YYYYMMDD)
            query_type: 조회구분 ("1":주문순, "2":역순)
            market_deal_type: 시장구분 ("5":KRX금현물, 고정)
            stock_bond_type: 주식채권구분 ("0":전체, "1":주식, "2":채권)
            sell_buy_type: 매도수구분 ("0":전체, "1":매도, "2":매수)
            stock_code: 종목코드 (전체 조회는 빈값)
            from_order_no: 시작주문번호 (전체 조회는 빈값)
            domestic_exchange_type: 국내거래소구분 ("%":전체, "KRX", "NXT", "SOR")
        """
        self._validate_account_no()
        self._validate_date(order_date, "order_date")
        if query_type not in {"1", "2"}:
            raise ValueError("query_type must be one of 1, 2")
        if stock_bond_type not in {"0", "1", "2"}:
            raise ValueError("stock_bond_type must be one of 0, 1, 2")
        if sell_buy_type not in {"0", "1", "2"}:
            raise ValueError("sell_buy_type must be one of 0, 1, 2")
        if domestic_exchange_type not in {"%", "KRX", "NXT", "SOR"}:
            raise ValueError("domestic_exchange_type must be one of %, KRX, NXT, SOR")
        params = {
            "acnt_no": self.account_no,
            "ord_dt": order_date,
            "qry_tp": query_type,
            "mrkt_deal_tp": market_deal_type,
            "stk_bond_tp": stock_bond_type,
            "slby_tp": sell_buy_type,
            "stk_cd": stock_code,
            "fr_ord_no": from_order_no,
            "dmst_stex_tp": domestic_exchange_type,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_order_execution_all"],
            endpoint="account",
            data=params,
        )

    def get_gold_order_execution(
        self,
        order_date: str,
        query_type: str = "1",
        stock_bond_type: str = "0",
        sell_buy_type: str = "0",
        stock_code: str = "",
        from_order_no: str = "",
        domestic_exchange_type: str = "%",
    ) -> Dict[str, Any]:
        """금현물 주문체결조회 (kt50031)

        Args:
            order_date: 주문일자 (YYYYMMDD)
            query_type: 조회구분 ("1":주문순, "2":역순, "3":미체결, "4":체결내역만)
            stock_bond_type: 주식채권구분 ("0":전체, "1":주식, "2":채권)
            sell_buy_type: 매도수구분 ("0":전체, "1":매도, "2":매수)
            stock_code: 종목코드 (전체 조회는 빈값)
            from_order_no: 시작주문번호 (전체 조회는 빈값)
            domestic_exchange_type: 국내거래소구분 ("%":전체, "KRX", "NXT", "SOR")
        """
        self._validate_account_no()
        self._validate_date(order_date, "order_date")
        if query_type not in {"1", "2", "3", "4"}:
            raise ValueError("query_type must be one of 1, 2, 3, 4")
        if stock_bond_type not in {"0", "1", "2"}:
            raise ValueError("stock_bond_type must be one of 0, 1, 2")
        if sell_buy_type not in {"0", "1", "2"}:
            raise ValueError("sell_buy_type must be one of 0, 1, 2")
        if domestic_exchange_type not in {"%", "KRX", "NXT", "SOR"}:
            raise ValueError("domestic_exchange_type must be one of %, KRX, NXT, SOR")
        params = {
            "acnt_no": self.account_no,
            "ord_dt": order_date,
            "qry_tp": query_type,
            "stk_bond_tp": stock_bond_type,
            "sell_tp": sell_buy_type,
            "stk_cd": stock_code,
            "fr_ord_no": from_order_no,
            "dmst_stex_tp": domestic_exchange_type,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_order_execution"],
            endpoint="account",
            data=params,
        )

    def get_gold_trade_history(
        self,
        start_date: str,
        end_date: str,
        history_type: str = "0",
        stock_code: str = "",
    ) -> Dict[str, Any]:
        """금현물 거래내역조회 (kt50032)

        Args:
            start_date: 시작일자 (YYYYMMDD)
            end_date: 종료일자 (YYYYMMDD)
            history_type: 구분 ("0":전체, "1":입출금, "2":출고, "3":매매, "4":매수,
                "5":매도, "6":입금, "7":출금)
            stock_code: 종목코드 (전체 조회는 빈값)
        """
        self._validate_account_no()
        self._validate_date_range(start_date, end_date)
        if history_type not in {"0", "1", "2", "3", "4", "5", "6", "7"}:
            raise ValueError("history_type must be one of 0, 1, 2, 3, 4, 5, 6, 7")
        params = {
            "acnt_no": self.account_no,
            "strt_dt": start_date,
            "end_dt": end_date,
            "tp": history_type,
            "stk_cd": stock_code,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_trade_history"], endpoint="account", data=params
        )

    def get_gold_unfilled(
        self,
        order_date: str,
        query_type: str = "1",
        market_deal_type: str = "5",
        stock_bond_type: str = "0",
        sell_buy_type: str = "0",
        stock_code: str = "",
        from_order_no: str = "",
        domestic_exchange_type: str = "%",
    ) -> Dict[str, Any]:
        """금현물 미체결조회 (kt50075)

        Args:
            order_date: 주문일자 (YYYYMMDD)
            query_type: 조회구분 ("1":주문순, "2":역순)
            market_deal_type: 시장구분 ("5":KRW금현물, 고정)
            stock_bond_type: 주식채권구분 ("0":전체, "1":주식, "2":채권)
            sell_buy_type: 매도수구분 ("0":전체, "1":매도, "2":매수)
            stock_code: 종목코드 (전체 조회는 빈값)
            from_order_no: 시작주문번호 (전체 조회는 빈값)
            domestic_exchange_type: 국내거래소구분 ("%":전체, "KRX", "NXT", "SOR")
        """
        self._validate_account_no()
        self._validate_date(order_date, "order_date")
        if query_type not in {"1", "2"}:
            raise ValueError("query_type must be one of 1, 2")
        if stock_bond_type not in {"0", "1", "2"}:
            raise ValueError("stock_bond_type must be one of 0, 1, 2")
        if sell_buy_type not in {"0", "1", "2"}:
            raise ValueError("sell_buy_type must be one of 0, 1, 2")
        if domestic_exchange_type not in {"%", "KRX", "NXT", "SOR"}:
            raise ValueError("domestic_exchange_type must be one of %, KRX, NXT, SOR")
        params = {
            "acnt_no": self.account_no,
            "ord_dt": order_date,
            "qry_tp": query_type,
            "mrkt_deal_tp": market_deal_type,
            "stk_bond_tp": stock_bond_type,
            "sell_tp": sell_buy_type,
            "stk_cd": stock_code,
            "fr_ord_no": from_order_no,
            "dmst_stex_tp": domestic_exchange_type,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_unfilled"], endpoint="account", data=params
        )

    # ========== 시세 (ka50010, ka50012, ka50087, ka50100, ka50101) ==========

    def get_gold_conclusion_trend(self, stock_code: str) -> Dict[str, Any]:
        """금현물체결추이 (ka50010)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
        """
        params = {"stk_cd": self._normalize_gold_code(stock_code)}
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_conclusion_trend"],
            endpoint="market_condition",
            data=params,
        )

    def get_gold_daily_trend(
        self, stock_code: str, base_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """금현물일별추이 (ka50012)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            base_date: 기준일자 (YYYYMMDD, 선택)
        """
        params = {"stk_cd": self._normalize_gold_code(stock_code)}
        if base_date:
            params["base_dt"] = self._validate_date(base_date, "base_date")
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_daily_trend"],
            endpoint="market_condition",
            data=params,
        )

    def get_gold_expected_execution(self, stock_code: str) -> Dict[str, Any]:
        """금현물예상체결 (ka50087)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
        """
        params = {"stk_cd": self._normalize_gold_code(stock_code)}
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_expected_execution"],
            endpoint="market_condition",
            data=params,
        )

    def get_gold_market_price(self, stock_code: str) -> Dict[str, Any]:
        """금현물 시세정보 (ka50100)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
        """
        params = {"stk_cd": self._normalize_gold_code(stock_code)}
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_market_price"],
            endpoint="market_condition",
            data=params,
        )

    def get_gold_orderbook(self, stock_code: str, tick_scope: str = "1") -> Dict[str, Any]:
        """금현물 호가 (ka50101)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            tick_scope: 틱범위 ("1","3","5","10","30")
        """
        self._validate_code(tick_scope, self.GOLD_TICK_SCOPES, "tick_scope")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "tic_scope": tick_scope,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_orderbook"],
            endpoint="market_condition",
            data=params,
        )

    # ========== 투자자 (ka52301) ==========

    def get_gold_investor_status(self) -> Dict[str, Any]:
        """금현물투자자현황 (ka52301)"""
        params = {"acnt_no": self.account_no}
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_investor_status"],
            endpoint="foreign_institution",
            data=params,
        )

    # ========== 차트 (ka50079 ~ ka50083, ka50091, ka50092) ==========

    def get_gold_tick_chart(
        self, stock_code: str, tick_scope: str = "1", upd_stkpc_tp: str = "1"
    ) -> Dict[str, Any]:
        """금현물틱차트조회요청 (ka50079)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            tick_scope: 틱범위 ("1","3","5","10","30")
            upd_stkpc_tp: 수정주가구분 ("0" or "1")
        """
        self._validate_code(tick_scope, self.GOLD_TICK_SCOPES, "tick_scope")
        self._validate_code(upd_stkpc_tp, self.GOLD_UPD_TYPES, "upd_stkpc_tp")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "tic_scope": tick_scope,
            "upd_stkpc_tp": upd_stkpc_tp,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_tick_chart"], endpoint="chart", data=params
        )

    def get_gold_minute_chart(
        self, stock_code: str, tick_scope: str = "1", upd_stkpc_tp: str = "1"
    ) -> Dict[str, Any]:
        """금현물분봉차트조회요청 (ka50080)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            tick_scope: 틱범위/분간격 ("1","3","5","10","15","30","45","60")
            upd_stkpc_tp: 수정주가구분 ("0" or "1")
        """
        self._validate_code(tick_scope, self.GOLD_MINUTE_SCOPES, "tick_scope")
        self._validate_code(upd_stkpc_tp, self.GOLD_UPD_TYPES, "upd_stkpc_tp")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "tic_scope": tick_scope,
            "upd_stkpc_tp": upd_stkpc_tp,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_minute_chart"], endpoint="chart", data=params
        )

    def get_gold_daily_chart(
        self,
        stock_code: str,
        base_date: Optional[str] = None,
        upd_stkpc_tp: str = "1",
    ) -> Dict[str, Any]:
        """금현물일봉차트조회요청 (ka50081)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            base_date: 기준일자 (YYYYMMDD, 선택)
            upd_stkpc_tp: 수정주가구분 ("0" or "1")
        """
        self._validate_code(upd_stkpc_tp, self.GOLD_UPD_TYPES, "upd_stkpc_tp")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "upd_stkpc_tp": upd_stkpc_tp,
        }
        if base_date:
            params["base_dt"] = self._validate_date(base_date, "base_date")
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_daily_chart"], endpoint="chart", data=params
        )

    def get_gold_weekly_chart(
        self,
        stock_code: str,
        base_date: Optional[str] = None,
        upd_stkpc_tp: str = "1",
    ) -> Dict[str, Any]:
        """금현물주봉차트조회요청 (ka50082)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            base_date: 기준일자 (YYYYMMDD, 선택)
            upd_stkpc_tp: 수정주가구분 ("0" or "1")
        """
        self._validate_code(upd_stkpc_tp, self.GOLD_UPD_TYPES, "upd_stkpc_tp")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "upd_stkpc_tp": upd_stkpc_tp,
        }
        if base_date:
            params["base_dt"] = self._validate_date(base_date, "base_date")
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_weekly_chart"], endpoint="chart", data=params
        )

    def get_gold_monthly_chart(
        self,
        stock_code: str,
        base_date: Optional[str] = None,
        upd_stkpc_tp: str = "1",
    ) -> Dict[str, Any]:
        """금현물월봉차트조회요청 (ka50083)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            base_date: 기준일자 (YYYYMMDD, 선택)
            upd_stkpc_tp: 수정주가구분 ("0" or "1")
        """
        self._validate_code(upd_stkpc_tp, self.GOLD_UPD_TYPES, "upd_stkpc_tp")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "upd_stkpc_tp": upd_stkpc_tp,
        }
        if base_date:
            params["base_dt"] = self._validate_date(base_date, "base_date")
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_monthly_chart"], endpoint="chart", data=params
        )

    def get_gold_intraday_tick_chart(
        self, stock_code: str, tick_scope: str = "1"
    ) -> Dict[str, Any]:
        """금현물당일틱차트조회요청 (ka50091)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            tick_scope: 틱범위 ("1","3","5","10","30")
        """
        self._validate_code(tick_scope, self.GOLD_TICK_SCOPES, "tick_scope")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "tic_scope": tick_scope,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_intraday_tick_chart"],
            endpoint="chart",
            data=params,
        )

    def get_gold_intraday_minute_chart(
        self, stock_code: str, tick_scope: str = "1"
    ) -> Dict[str, Any]:
        """금현물당일분봉차트조회요청 (ka50092)

        Args:
            stock_code: 금현물 종목코드 (예: "M04020000")
            tick_scope: 틱범위/분간격 ("1","3","5","10","15","30","45","60")
        """
        self._validate_code(tick_scope, self.GOLD_MINUTE_SCOPES, "tick_scope")
        params = {
            "stk_cd": self._normalize_gold_code(stock_code),
            "tic_scope": tick_scope,
        }
        return self.make_tr_request(
            tr_code=self.TR_CODES["gold_intraday_minute_chart"],
            endpoint="chart",
            data=params,
        )
