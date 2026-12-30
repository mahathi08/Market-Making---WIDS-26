"""
Week 1: your own order book 📒

Before you start, read learn/orderbook_guide.md. It explains what every function here is
responsible for, with small examples. This file only has the code.

Already written for you: Order, the book's data in __init__, and the helpers
_new_order, _record_trade, _book_side and _rest. Read them first, you'll use them.
You write everything marked  # TODO  (replace the `raise NotImplementedError` line).

Check your work any time with:   pytest week1 -k "not optional"
Watch your book work with:        python week1/tools/demo.py --step
"""

from collections import deque

import pandas as pd

TRADE_COLUMNS = ["price", "qty", "buyer", "seller", "buy_id", "sell_id", "aggressor", "time"]


class Order:
    """One order. Already written."""

    def __init__(self, id, trader, side, price, qty, time):
        self.id = id              # given by the book: 1, 2, 3, ...
        self.trader = trader      # a name like "Bea"
        self.side = side          # "buy" or "sell"
        self.price = price        # the limit price, or None for a market order
        self.qty = qty            # shares STILL UNFILLED: goes down as the order fills
        self.orig_qty = qty       # the size when it was sent
        self.time = time          # when it arrived, by the book's clock (earlier = smaller)

    def filled(self):
        """How many shares of this order have traded so far."""
        return self.orig_qty - self.qty

    def __repr__(self):   # what print(order) shows
        price = "market" if self.price is None else self.price
        return f"Order(#{self.id} {self.trader} {self.side} {self.qty}/{self.orig_qty} @ {price}, t={self.time})"


class OrderBook:
    """The matching engine. FIFOBook and ProRataBook inherit all of this and only change `allocate`."""

    def __init__(self):
        # Already written. This is everything the book knows:
        self.bids = {}     # price -> deque of resting buy Orders, earliest first
        self.asks = {}     # price -> deque of resting sell Orders, earliest first
        self.orders = {}   # id -> Order, for every order resting in the book
        self.trades = []   # list of trade dicts, oldest first
        self.clock = 0     # goes up by 1 for every new order

    # ---------------- helpers: already written ----------------

    def _new_order(self, trader, side, price, qty):
        """Check the inputs (ValueError if they're wrong), tick the clock, and make an Order."""
        if side not in ("buy", "sell"):
            raise ValueError(f"side must be 'buy' or 'sell', got {side!r}")
        if qty <= 0:
            raise ValueError(f"qty must be positive, got {qty}")
        if price is not None and price <= 0:
            raise ValueError(f"price must be positive, got {price}")
        self.clock += 1
        return Order(self.clock, trader, side, price, qty, self.clock)

    def _record_trade(self, incoming, resting, qty):
        """Add one trade to self.trades, at the RESTING order's price."""
        buy, sell = (incoming, resting) if incoming.side == "buy" else (resting, incoming)
        self.trades.append({
            "price": resting.price, "qty": qty,
            "buyer": buy.trader, "seller": sell.trader,
            "buy_id": buy.id, "sell_id": sell.id,
            "aggressor": incoming.side, "time": incoming.time,
        })

    def _book_side(self, side):
        """self.bids for "buy", self.asks for "sell"."""
        return self.bids if side == "buy" else self.asks

    def _rest(self, order):
        """Put an order at the BACK of the queue at its price, and remember it in self.orders."""
        levels = self._book_side(order.side)
        levels.setdefault(order.price, deque()).append(order)
        self.orders[order.id] = order

    # ---------------- 1. quotes ----------------

    def best_bid(self):
        # TODO
        if not self.bids:
            return None
        return max(self.bids)

    def best_ask(self):
        # TODO
        if not self.asks:
            return None
        return min(self.asks)

    def spread(self):
        # TODO
        bid = self.best_bid()
        ask = self.best_ask()
        if bid is None or ask is None:
            return None
        return ask - bid

    def mid(self):
        # TODO
        bid = self.best_bid()
        ask = self.best_ask()
        if bid is None or ask is None:
            return None
        return (bid + ask) / 2

    def depth(self, side, levels=5):
        # TODO
        book_side = self._book_side(side)
        prices = sorted(book_side, reverse=(side == "buy"))
        ans = []
        for p in prices[:levels]:
            q = book_side[p]
            tot_qty = sum(ord.qty for ord in q)
            num_ord = len(q)
            ans.append((p, tot_qty, num_ord))
        return ans

    # ---------------- 2. matching ----------------

    def _crosses(self, order, level_price):
        # TODO
        if order.price is None:
            return True
        if order.side == "buy":
            return order.price >= level_price
        return order.price <= level_price

    def _match(self, order):
        # TODO
        if order.side == "buy":
            ag = self.asks
        else:
            ag = self.bids
        while order.qty > 0 and ag:
            if order.side == "buy":
                best_p = min(ag)
            else:
                best_p = max(ag)
            if not self._crosses(order, best_p):
                break
            q = ag[best_p]
            alloc = self.allocate(q, order.qty)
            for rst, qty in alloc:
                self._record_trade(order, rst, qty)
                order.qty -= qty
                rst.qty -= qty
            rem = deque()
            for r in q:
                if r.qty == 0:
                    del self.orders[r.id]
                else:
                    rem.append(r)
            if rem:
                ag[best_p] = rem
            else:
                del ag[best_p]

    def allocate(self, queue, qty):
        # Nothing to write here: FIFOBook and ProRataBook each have their own allocate.
        raise NotImplementedError("allocate is written in FIFOBook and ProRataBook")

    def add_limit(self, trader, side, price, qty, tif="GTC"):
        if tif != "GTC":   # keep this line until you try the optional IOC/FOK extra
            raise NotImplementedError("optional: IOC and FOK orders")
        # TODO
        ord = self._new_order(trader, side, price, qty)
        self._match(ord)
        if ord.qty > 0:
            self._rest(ord)
        return ord.id

    def add_market(self, trader, side, qty):
        # TODO
        ord = self._new_order(trader, side, None, qty)
        self._match(ord)
        return ord.filled()

    # ---------------- 4. cancel and the trade log ----------------

    def cancel(self, order_id):
        # TODO
        if order_id not in self.orders:
            return False
        ord = self.orders[order_id]
        book_side = self._book_side(ord.side)
        q = book_side[ord.price]
        q.remove(ord)
        if not q:
            del book_side[ord.price]
        del self.orders[order_id]
        return True
    
    def trades_df(self):
        # TODO
        return pd.DataFrame(self.trades, columns=TRADE_COLUMNS)

    # ---------------- optional ----------------

    def modify(self, order_id, new_price=None, new_qty=None):
        # OPTIONAL
        raise NotImplementedError("optional: modify")


class FIFOBook(OrderBook):
    """Price-time priority: at the same price, the earliest order fills first."""

    def allocate(self, queue, qty):
        # TODO (step 3)
        ans=[]
        for ord in queue:
            if qty == 0:
                break
            done = min(ord.qty, qty)
            ans.append((ord, done))
            qty -= done
        return ans


class ProRataBook(OrderBook):
    """Pro-rata: at the same price, fills are split in proportion to order size."""

    def allocate(self, queue, qty):
        # TODO (step 5)
        orders = list(queue)
        tot = sum(order.qty for order in orders)
        qty = min(qty, tot)
        if tot == 0:
            return []
        fills = [qty * order.qty // tot for order in orders]
        rem = qty - sum(fills)
        for i in range(len(orders)):
            if rem == 0:
                break
            if fills[i] < orders[i].qty:
                fills[i] += 1
                rem -= 1
        return [(order, fill) for order, fill in zip(orders, fills) if fill > 0]


def call_auction(orders):
    # OPTIONAL
    raise NotImplementedError("optional: call_auction")
