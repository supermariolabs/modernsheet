---
title: Privacy
slug: privacy
other: privacy
description: Privacy policy of Modern Sheet and the modernsheet.app website.
---

# Privacy policy

*Last updated: 3 December 2026*

Modern Sheet is an application that runs on your device. The app uses no advertising, analytics or tracking and **sends nothing by itself**. We receive data only if **you** send us an [error report](#error-reports-optional). The website uses visit statistics only if you accept them (see [Site statistics](#site-statistics)).

## Data on your device

Songs, settings, the library index and the local copy of a synced library stay on your device, in the app's data folder (on iPad and iPhone the library is in the app's folder that you see in the **Files** app). None of this data is sent to us, except what you choose to put in an error report.

The app does not ask for access to the camera, microphone, location, contacts or photos. It uses the network only if you connect Google Drive, import a song from a public chordsheet.com link or send an error report.

## Files you share or export

When you use *Share*, *Export PDF*, *Save as* or *Export the library*, the file goes **only where you choose** (another app, a folder, a message), through the operating system's dialogs. When you import a file, the app reads only the one you picked. A song's PDF also holds its `.chs` source as an attachment, with the comments and notes you wrote in it: whoever gets the PDF can read them.

## Google Drive (optional)

If you connect Google Drive to sync your library:

- the app asks Google only for the **`drive.file`** permission: it can see and change **only the files it creates** (the library folder and the songs in it), not the rest of your Drive;
- you sign in with the code entered at google.com/device; the **access token** is stored only on your device, in the app's data folder, and is deleted with *Disconnect*;
- songs travel directly between your device and your Google Drive, with no intermediary;
- the app reads your email address only to show which account is connected and to keep the libraries of different accounts apart on the device.

The use of information received from Google APIs adheres to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the *Limited Use* requirements. You can revoke access at any time from your [Google Account security page](https://myaccount.google.com/permissions).

## chordsheet.com (optional)

If you import a song from its **public link**, the app asks chordsheet.com for **that page only**, when you press *Import*, with no login and sending no other data; as with any visit to a website, chordsheet.com sees the IP address. Importing a `.txt` file connects to nothing. The [command-line tool](https://github.com/supermariolabs/modernsheet/tree/main/tools/chordsheet_import) that imports the songs of your account runs on your computer: the email and password are sent **only to chordsheet.com** to log in and the **password is never stored**.

## Error reports (optional)

With the round *Report a problem* button you can tell us what does not work. **It is sent only when you press *Send***, and the window first shows the technical data that will leave.

- **What we receive**: the text you write; the technical data (app version, operating system, language, window size, open screen, song format, kind of sync, last internal errors cleaned of paths, email addresses and quoted texts); your **email only if you write it**; the **source of the open song only if you tick the box**, which is off.
- **What it is for**: fixing errors and, if you leave your email, answering you. Legal basis: your consent, which you give by pressing *Send*. We use these data for nothing else and do not sell them.
- **Where they go**: our service hosted by **Cloudflare** receives the report and records it in a **private** archive on **GitHub**. Both providers are based in the United States and may process data outside the European Union. The service does not read or keep your IP address, which Cloudflare processes to run and protect its network: see the policies of [Cloudflare](https://www.cloudflare.com/privacypolicy/) and [GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement).
- **For how long**: **12 months**, then the report is deleted. You can ask for a copy or an earlier deletion by writing to [privacy@modernsheet.app](mailto:privacy@modernsheet.app) with the **number** the app showed you. You can also contact the data protection authority of your country.

## The modernsheet.app website

The website is hosted by GitHub Pages. The Download page asks GitHub (api.github.com) for the details of the latest published version, to show its number and date. GitHub may record technical data about visits (for example the IP address) to run and protect the service: see [GitHub's privacy statement](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement).

### Site statistics

To know how many people visit the site and which pages they read, the site uses **Google Analytics 4** (Google Ireland Ltd.), **only if you accept it** in the box shown on your first visit: before you choose nothing is loaded from Google and no cookie is written. If you accept, Google Analytics uses its cookies (`_ga`, `_ga_…`, lasting up to 2 years) and receives technical data about the visit (pages viewed, referrer, device and browser type, country, IP address, which Google Analytics 4 does not store); advertising signals and ad personalisation are off. We use them only in aggregate. Legal basis: your consent, which you can change at any time with the **Cookies** link at the bottom of every page (if you withdraw it, the Google Analytics cookies are deleted). Your choice is kept in your browser. Details: [Google's privacy policy](https://policies.google.com/privacy), [how Google uses data from sites](https://policies.google.com/technologies/partner-sites). **The Modern Sheet app does not use Google Analytics** or any other analytics.

## Deleting data

Uninstalling the app deletes all its data from the device. *Disconnect* in *Settings › Sync* deletes the Google token; the songs on Google Drive remain yours and you manage them from your Drive. All we keep are the error reports you sent: they are deleted after 12 months, or earlier if you ask ([how](#error-reports-optional)).

## Children

The app is not directed at children. If you are a minor, do not leave your email in an error report without a parent's consent.

## Changes

If this policy changes, the new version is published on this page with its update date.

## Contact

For questions about this policy or your data, write to **[privacy@modernsheet.app](mailto:privacy@modernsheet.app)**, or open an issue in the [project repository]({{repo}}/issues).
