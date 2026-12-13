# Payment Gateway Timeouts

## Symptoms

Payment requests take unusually long to complete.
The application records gateway timeout errors.
Users may see failed or pending payment messages.
Payment requests may have inconsistent completion status.

## First Checks

Check payment endpoint response times.
Inspect application logs for gateway timeout messages.
Check whether the payment provider reports an outage.
Verify DNS and network connectivity to the gateway.
Compare the error rate with normal application traffic.

## Common Causes

The external payment provider may be experiencing high latency.
Network connectivity may be unstable.
The application timeout configuration may be too restrictive.
The payment provider may be rate limiting requests.
Database operations may be delaying payment processing.

## Recovery and Verification

Check the provider's service status before changing application settings.
Confirm whether a timed-out payment actually completed.
Avoid blindly retrying a payment without checking its transaction status.
Use an idempotency key when retrying supported payment requests.
Monitor payment response times and error rates after recovery.
Escalate persistent provider-side failures to the payment team.