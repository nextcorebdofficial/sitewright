# Payments, provider by provider

The rules in `backend.md` hold everywhere. This file covers choosing a provider and the order of calls. Confirm fees, countries and endpoints in the provider's current docs, and test every path in its sandbox.

## Choose

1. Where is the **merchant** registered, and into which bank account must money arrive? This removes most options.
2. How do the customers already pay: cards, mobile wallet, bank transfer, cash on delivery?
3. One-off, subscription, deposit, or pay-out to sellers? Not every provider does all four.
4. Compare total cost per sale, payout delay, refund handling and the documents they ask for.

Prefer the provider's hosted payment page. Card numbers then never touch the site.

## The order of calls (every provider)

1. Customer presses Pay. The server creates the order as `pending`, with its own prices, currency and a unique order number.
2. The server asks the provider for a payment, stores the provider's payment id on the order, and redirects.
3. The customer returns to the success page. Show "We are confirming your payment". The return address proves nothing: anyone can open it.
4. The server confirms with the provider, by signed webhook or by asking its API. It compares the **amount, currency, order number and status** with its own order, then marks it paid, once.
5. A scheduled job asks the provider about orders that stayed `pending`, because customers close the tab and webhooks get lost.

Test all of these: paid, declined, cancelled, tab closed after paying, same webhook twice, webhook before the customer returns, amount changed in the browser, refund in full and in part.

## Cards and subscriptions: Stripe

Create a Checkout Session on the server; fulfil from the `checkout.session.completed` webhook after the SDK verifies the signature against the raw body, and check `payment_status` is `paid`, because some methods finish later (`checkout.session.async_payment_succeeded`). Send an idempotency key when creating. Subscriptions follow `customer.subscription.*` and `invoice.*` events; cancelling belongs in the customer portal. Not available to merchants in every country.

## Bangladesh: bKash

Checked against developer.bka.sh on 2026-12-19 (Tokenized Checkout v2, without agreement):

1. Grant Token, on the server only. It lasts an hour by default and may be requested only twice an hour, so store it and share it between requests; never ask for one per payment.
2. Create Payment with `amount`, `currency` `BDT`, `intent` `sale`, `merchantInvoiceNumber`, `payerReference` and `callbackURL`. Redirect the customer to the bKash page.
3. bKash sends the customer back to `callbackURL` with a status. On success call **Execute Payment**; the money moves only then. A `paymentId` lives 24 hours and can be executed once.
4. Paid means `transactionStatus` is `Completed` and the amount and invoice number match. Store `trxId`.
5. Execute can time out (limit 30 seconds). Do not execute again; call **Query Payment** and use its answer.
6. bKash can also send signed payment notifications to a listener address that its support team registers.

Field names differ between v1.2 and v2, and the merchant's account decides which one applies.

## Bangladesh: SSLCommerz

One integration for cards, wallets and bank payments. Create a session on the server and redirect. On the server notification (IPN), call the Order Validation API with the `val_id` and compare amount, currency and transaction id with the order before marking it paid. Its documentation site could not be reached when this was written (2026-12-19), so read the current field names and status values there before coding.

## Cash on delivery

The most common choice in many markets, and it needs its own design: confirm the phone by code or call, limit open orders per number, take the delivery fee in advance for far zones, and record delivered, returned and collected separately. Reserve stock when the order is confirmed.

## Marketplaces

Splitting money between sellers may need a licence. Use a provider product made for it, and have the owner ask a professional.
