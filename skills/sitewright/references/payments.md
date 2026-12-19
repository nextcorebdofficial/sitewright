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

One integration for cards, wallets and bank payments. Checked on 2026-12-19 against SSLCommerz's own Laravel library (github.com/sslcommerz/SSLCommerz-Laravel); its documentation site did not open that day, so confirm field names there as well.

1. Test on `https://sandbox.sslcommerz.com`, live on `https://securepay.sslcommerz.com`. Store id and store password differ between them, and the store password is not the merchant panel password.
2. Create the session on the server: POST to `/gwprocess/v4/api.php` with the order's `tran_id`, amount, currency and the success, fail, cancel and IPN addresses. Redirect to the `GatewayPageURL` it returns.
3. SSLCommerz posts to the IPN address. Exempt that route (and the return pages, which also arrive by POST) from CSRF checks, and nothing else.
4. Ask `/validator/api/validationserverAPI.php` with `val_id`, `store_id` and `store_passwd`. The password travels in the address, so call it from the server only and keep it out of logs.
5. Paid means `status` is `VALID` or `VALIDATED`, `tran_id` is the order's, and the money matches: `amount` for BDT, `currency_amount` with `currency_type` for other currencies. Then mark the order paid, once.

Two things in the sample code to change: it accepts a difference of almost 1 taka, so compare exactly in paisa; and its localhost switch turns off certificate checks, which must never reach the live site.

## Cash on delivery

The most common choice in many markets, and it needs its own design: confirm the phone by code or call, limit open orders per number, take the delivery fee in advance for far zones, and record delivered, returned and collected separately. Reserve stock when the order is confirmed.

## Marketplaces

Splitting money between sellers may need a licence. Use a provider product made for it, and have the owner ask a professional.
