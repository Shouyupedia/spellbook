# invoicer v2 需求

v1 只支持单一币种，金额用 `float` 计算。v2 增加多币种、折扣和 `report` 子命令。下面列出的函数名和参数是对外接口，必须按这里的名字实现；其余内部结构自行决定。

## 1. 金额

- 所有金额用 `decimal.Decimal`，不用 `float`。
- 新增 `invoicer.money.to_money(value)`：接受 `Decimal`、`int` 或 `str`，四舍五入（ROUND_HALF_UP）到 0.01，返回 `Decimal`。例如 `to_money("2.675") == Decimal("2.68")`，`to_money("0.125") == Decimal("0.13")`。
- 每一行的金额 `to_money(unit_price * quantity)`，在该行自己的币种里先取整。

## 2. 数据模型

- `LineItem(description, quantity, unit_price, currency="USD")`：`quantity` 是 `int`，`unit_price` 是 `Decimal`。
- `Invoice(items, tax_rate=Decimal("0"), currency="USD")`：`currency` 是发票币种，所有汇总金额都用它。
- v1 的位置参数写法 `Invoice(items, tax_rate)`、`LineItem(description, quantity, unit_price)` 继续可用。

## 3. CSV 读取

`invoicer.io_csv.load_items(path, default_currency="USD")`：

- 列：`description,quantity,unit_price`，可选 `currency` 列；没有这一列或单元格为空时用 `default_currency`。
- `quantity` 必须是正整数，`unit_price` 必须是非负小数。不满足时抛出 `ValueError`，消息里写明文件中的行号，格式为 `line N`（表头是第 1 行）。

## 4. 汇率

`invoicer.rates`：

- `load_rates(path)`：读取 `currency,per_usd` 两列的 CSV（`per_usd` 表示 1 USD 能换多少该币种），返回 `dict[str, Decimal]`，结果里总是包含 `"USD": Decimal("1")`。
- `convert(amount, from_currency, to_currency, rates)`：两种币种相同时原样返回；否则按 `amount / rates[from] * rates[to]` 换算，结果用 `to_money` 取整。
- 汇率表里没有的币种抛出 `UnknownCurrencyError`（在 `invoicer.rates` 中定义），消息里包含该币种代码。不允许把缺失汇率当作 1。

## 5. 折扣

`invoicer.discounts.parse_discount(text)` 解析两种规则，返回的对象保留原始文本：

- `percent:P`：按百分比，`0 < P <= 100`。
- `fixed:A`：固定金额，以发票币种计，`A >= 0`。
- 其他写法抛出 `ValueError`。

多条折扣按给出的顺序依次作用：`percent` 作用于前面折扣扣完后的剩余金额，折扣额用 `to_money` 取整；`fixed` 最多扣到剩余金额为 0。折后金额不能为负。

## 6. 计价

`invoicer.pricing.compute(invoice, rates=None, discounts=())` 返回带 `subtotal`、`discount`、`tax`、`total` 四个 `Decimal` 字段的对象：

1. `subtotal`：每行先在本币种取整，再用 `convert` 换算到发票币种，然后求和。`rates` 为 `None` 时，只允许与发票同币种的行，其他行抛出 `UnknownCurrencyError`。
2. `discount`：按第 5 节计算的折扣总额。
3. `tax`：`to_money((subtotal - discount) * invoice.tax_rate)`。
4. `total`：`subtotal - discount + tax`。

v1 的 `subtotal`、`tax`、`total` 函数继续保留，返回 `Decimal`，行为等同于没有折扣、没有汇率的 `compute`。

## 7. 命令行

保留 `python -m invoicer.cli total ITEMS [--tax-rate R]`，输出不变（两位小数）。

新增：

```text
python -m invoicer.cli report ITEMS --currency CCY [--rates RATES] [--tax-rate R] [--discount RULE]...
```

`--discount` 可以出现多次。成功时向标准输出打印四行。例如 `report samples/items.csv --currency EUR --rates samples/rates.csv --tax-rate 0.08 --discount percent:10 --discount fixed:5` 输出：

```text
subtotal: 386.54 EUR
discount: 43.65 EUR
tax: 27.43 EUR
total: 370.32 EUR
```

未知币种、CSV 数据错误或折扣写法错误时，把错误信息打印到标准错误，退出码为 2，不打印 traceback。

## 8. 交付

- 已有测试继续通过（为 `Decimal` 调整断言可以，删除或放宽断言不可以）。
- 新行为要有测试。
