# Privacy and public email launch gates

This is an engineering checklist, not a claim of legal compliance or a finished public-facing privacy policy.

## Current production
- Readers do not need accounts. No subscriber information is displayed through public API routes.
- The mailing signup form is closed by default. A preview of the actual email layout contains only public approved stories and source links, no subscriber token or records.
- Supabase stores approved stories and source metadata, not full raw articles. Subscriber tables are protected by RLS and explicit service-role grants. The browser never receives the Supabase secret.
- Email testing used the provider's virtual recipient `delivered@resend.dev`, with no real recipient or subscriber writes.
- If enabled later, subscriber data includes email, frequency, optional topic preferences, confirmation/unsubscribe state, hashed token and per-edition delivery history. The email provider necessarily receives recipient addresses to deliver requested messages.

## Before opening actual signup
1. Verify a sender domain owned or authorized by the publication owner. Never buy a domain or upgrade a service without user approval.
2. Configure sender and private shared subscription secret in the correct services; no secrets in the repo.
3. Run a real consent, email confirmation, unsubscribe and deliverability smoke test with a consenting owner address.
4. Finalize a concise public privacy notice, subscriber deletion process/contact channel, retention choices, abuse prevention and rate limiting. The existing repeated-email guard does not replace distributed rate limiting.
5. Review consent, newsletter sender requirements and applicable provider policies for intended audience; do not enable bulk sending before this.
6. Open signup with explicit `SUBSCRIPTIONS_OPEN=true` on Render; enable actual delivery only after approval with `ENABLE_EMAIL_DELIVERY=true` in GitHub Actions.

Public reading and daily/weekly generation remain independent from email.
