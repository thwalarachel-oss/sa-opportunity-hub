# Switch on email alerts

You need about 10 minutes, a computer and the Google account that will send the emails.

1. Make a new Google Sheet called "SA Opportunity Hub Alerts". Choose **Extensions > Apps Script**. (Do not use the Submissions sheet: the script that runs your current forms may be there.)
2. Delete the example code, paste everything from `Code.gs` and save.
3. Choose `setup` next to the Run button, press **Run**, and allow the permissions. An "Alerts" tab appears.
4. Choose **Deploy > New deployment > Web app**. Execute as: **Me**. Who has access: **Anyone**. Press Deploy and copy the address that ends in `/exec`.
5. Put that address in `data/site.json` as `alerts_url`. The sign-up form with topics replaces the simple one at the next daily build.
6. Sign up with your own address and check that the confirmation and stop links work.

Limits: a free Gmail account can send about 100 emails a day. Before you have 90 subscribers, move to a newsletter service.
