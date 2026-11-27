# The Railway template

What the maintainer sets up once, so that anyone using Junoview can get a
permanent live server with one click: **Deploy on Railway** on the
Servers page (File → Live servers → Get a permanent server).

## 1. Publish the image

`.github/workflows/live-image.yml` builds
`ghcr.io/alexborowiak/junoview-live` when it is run: Actions → **Live
server image** → **Run workflow**. A new package starts private. On
GitHub: your profile → **Packages** → **junoview-live** → **Package
settings** → **Change visibility** → **Public**.

## 2. Make the template

On railway.com: **Templates** (in your workspace) → **New Template**.
Add one service:

| Setting | Value |
|---|---|
| Source | Docker image: `ghcr.io/alexborowiak/junoview-live:latest` |
| Service name | `junoview-live` |
| Volume | mount path `/data` |
| Public networking | on (Railway gives it a `*.up.railway.app` address with HTTPS) |
| Variable `JUNOVIEW_LIVE_HOST_KEY` | `${{secret(32)}}` (a new random key for each person who deploys) |
| Variable `JUNOVIEW_PUBLIC_URL` | `https://${{RAILWAY_PUBLIC_DOMAIN}}` |

Do not set `PORT`: Railway sets it and the server reads it.

Name it "Junoview live server", describe it as "Share Junoview
presentations live from a server of your own (prototype)", and publish
it. Railway gives the template a link such as
`https://railway.com/deploy/abcd12`.

## 3. Put the link in Junoview

Set `SV_RAILWAY` in `src/junoview/assets/js/app.js` to that link, then
rebuild `docs/`. Until it is set, the Servers page shows the steps to do
by hand instead.

## What someone deploying it then does

1. **Deploy on Railway**, signing in to Railway with their own account
   (Hobby plan, about $5 a month).
2. When the service says it is running, open its **Deploy Logs** and copy
   the line that ends `#junoview-live-host=…` (the setup link).
3. In Junoview: **Connect an online server**, paste it, Connect.
