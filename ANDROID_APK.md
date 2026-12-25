# Android APK/AAB packaging

Bizledger is a PWA/TWA shell and should be published from the HTTPS-hosted Flask application.

## Requirements

- Production HTTPS URL (the Android system browser and PWA install require HTTPS).
- Set `BIZLEDGER_SECRET_KEY` to a strong random production value.
- Set `SESSION_COOKIE_SECURE=true`.
- Run `python -m flask --app app init-db`.
- Start the app with Gunicorn and configure the reverse proxy/load balancer for HTTPS.
- Confirm `/static/manifest.json`, `/static/sw.js`, and both icons are publicly reachable.

## Option A: Bubblewrap TWA

1. Install Node.js 18+ and JDK 17+.
2. Install Bubblewrap:
   `npm install -g @bubblewrap/cli`
3. Initialize against the deployed HTTPS URL:
   `bubblewrap init --manifest=https://your-domain.example/static/manifest.json`
4. Follow prompts for package name, signing key, app name, and host association.
5. Build:
   `bubblewrap build`
6. Output APK/AAB and Play Console files appear in the Bubblewrap project. Upload the signed AAB to Google Play.

TWA production requirements include Android app-link/Digital Asset Links verification (`assetlinks.json`) for the HTTPS host and Play signing configuration.

## Option B: Capacitor

1. Create or open a separate Capacitor shell:
   `npm init -y`
   `npm install @capacitor/core @capacitor/cli @capacitor/android`
   `npx cap init "Bizledger Pro" com.example.bizledger --web-dir=www`
2. Point the Android app to the HTTPS deployment. In `capacitor.config.json`, use:

```json
{
  "appId": "com.example.bizledger",
  "appName": "Bizledger Pro",
  "server": {
    "url": "https://your-domain.example",
    "cleartext": false
  }
}
```

3. Add Android:
   `npx cap add android`
4. Open/build:
   `npx cap open android`
5. In Android Studio, select Release, configure signing, and build an APK or Android App Bundle.

Use cleartext only for a local HTTP development test; never for production.
