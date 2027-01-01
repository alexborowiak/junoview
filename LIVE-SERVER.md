# Running a Junoview live server

**A prototype, in testing.** Live share lets several people edit one
presentation at once through a server your group runs. Nothing goes
through junoview.com, which only serves the app. This page covers where
that server can run.

It has not had an independent security review. Don't use it for anything
confidential yet.

## 1. On your own computer: nothing to run

In the local app (`junoview`), choose **File → Start live server**. A
**Servers** tab appears beside Home while it runs. Its page shows the
server's address, what it is sharing, and Stop, and connects online
servers too (**File → Live servers** opens it any time; **Pin** keeps the
tab). Then share a presentation with **File → Live share**, which also
starts the server if it is not running. Under *Live server* pick one of:

- **This computer.** The app starts a live server itself. Only you can
  reach it, so this is for trying it out.
- **This computer, open to people on this network.** The same, but people
  on your Wi-Fi or office network can open the link
  (`http://192.168.…:8800/…`). Windows asks once whether to let it through
  the firewall: allow it on private networks. It stops when the app stops,
  and the link only works while your computer is on and on that network.
  This is plain HTTP, so anyone on the network who can watch its traffic
  could read a passcode. Use it on a network you trust (home, a lab), not
  on public Wi-Fi.

It keeps its presentations in `%LOCALAPPDATA%\junoview-live` (Windows) or
`~/.local/share/junoview-live` (elsewhere).

## 2. Always on: a server of your own

For a link that works from anywhere, at any time, run it on a machine
that stays on, with HTTPS in front of it. The live server is plain HTTP.
The HTTPS layer (Caddy, or the hosting platform's own) is what keeps
passcodes and sign-in links private on the way.

The settings it reads from its environment:

| Variable | What it is |
|---|---|
| `PORT` | the port to listen on (platforms set this; default 8800) |
| `JUNOVIEW_PUBLIC_URL` | the `https://` address people reach it at, used in the links it hands out |
| `JUNOVIEW_LIVE_DATA` | the folder for its rooms, host key and signing secret. Keep it on a disk that lasts |
| `JUNOVIEW_LIVE_HOST_KEY` | set the host key yourself, instead of reading it from the log |
| `JUNOVIEW_SMTP_HOST`, `_PORT`, `_USER`, `_PASSWORD`, `_FROM` | a mail server, for the "only these email addresses" codes |

Behind a proxy, pass `--trust-proxy` (the Docker image does). The limit on
wrong passcodes then counts each visitor separately, instead of counting
everyone as the proxy.

### A small cloud server or a university VM, with Caddy

Any Linux machine with a domain name pointed at it (a university VM, or a
small Hetzner or DigitalOcean server):

```bash
pip install junoview            # or install from this repository
junoview --live-server --data /srv/junoview-live \
    --public-url https://slides.example.org --trust-proxy
```

Caddy then gets a certificate and forwards to it, in one command:

```bash
caddy reverse-proxy --from slides.example.org --to localhost:8800
```

Run both as services (systemd) so they come back after a reboot. If your
university already has a web proxy, ask IT to forward a name to port 8800
instead of using Caddy.

### A hosting platform: the ready-made image

The easiest way: in Junoview, **File → Live servers → Get a permanent
server** walks through it on Railway (about $5 a month), from the
website alone.

The server is a ready-made image, `ghcr.io/alexborowiak/junoview-live`,
built from this repository (`deploy/live/Dockerfile`).
Platforms such as Railway, Render and Fly.io run it as it is and provide
HTTPS themselves:

1. Make a new service from the Docker image
   `ghcr.io/alexborowiak/junoview-live:latest`.
2. Attach a **volume / persistent disk at `/data`**. Without one, every
   restart forgets the presentations and signs everyone out.
3. Set `JUNOVIEW_PUBLIC_URL` to the address the platform gives you, and
   `JUNOVIEW_LIVE_HOST_KEY` to a long random string. On Railway, press
   **Deploy** after that: it holds changes until then.
4. Keep it **always on**. A free plan that sleeps when idle drops
   everyone's live connection, and some have no persistent disk at all.

Then, in Junoview, open the Servers page (**File → Live servers**),
choose **Connect an online server**, and paste the address and host key,
or the setup link the server printed
(`https://<your address>/#junoview-live-host=<your host key>`), which holds
both. Opening that setup link in a browser does the same. **File → Live
share** then lists the server by name.

Each connected server on the Servers page has **Rename** (a name of your
own, which File → Live share uses too) and **Copy setup link** (to add it
on your other computer, or for a co-host: anyone with it can share on the
server). The page also shows how full the server's disk is, and says when
the server is older than Junoview and needs updating (on Railway: Update
in the service's settings, or Redeploy).

## Links, levels of access, and the live panel

A shared presentation has one or more **links**. Each link has its own
level and its own way in (anyone with the link, the link and a passcode,
or listed email addresses):

| Level | What its holders can do |
|---|---|
| Follow along | watch the slide the person who made the link is on, with their pointer and the sliders they move; look around and Rejoin live; comment and chat unless that person turns it off |
| Comment only | view, comment, reply, resolve; change or remove only their own comments |
| Change words only | also change the words in existing boxes and the notes, without moving, adding or deleting anything |
| Edit everything | anything (optionally with animations locked) |
| Present | edit everything, and present to the followers from another computer (see below); sees private questions |
| Admin | anything, and manage the links: make, change, remove, and make other admins |

The server checks every save against its link's level, so these limits
can't be got round from the browser. A refused change is undone on the
person's screen, with the reason. A save holds one presentation, and the
figures, clips and name of a presentation stay as they were when a
comment-only or words-only link saves.

A sign-in lasts 30 days from the last time it was used. Whoever shared a
presentation opens it again from **File → Live servers** if theirs has
run out.

Click the **Live** pill for the panel:

- **People:** who is here and on which slide.
- **Links** (admins only): each link's level, copy it, change how it gets
  in, remove it, make a new one, and turn copies on or off.
- **Changes:** who changed what, newest first. Clicking a slide goes to
  it.
- **Chat.**

### Lecturing: Follow along and the chat

Make a **Follow along** link (File → Live share, or New link in the
Links tab) and send it to the room. Up to 300 people can follow, apart
from the 60 who can edit or comment. Followers see what you show:
presenting, the slide as presented, click by click; editing, the whole
slide you are on. Your mouse shows as an arrow over the slide, with no
name; with the show's laser (P) or magnifier (M) in hand they see that
laser or magnifier, and a black or a white screen (B, W) is theirs too. A
slider you move on a slide moves for them as well, with the drawing it
changes or what the code printed for you. Code boxes, and drawings made in
Python, run on your computer only. Only your pointer is sent: theirs never
leave their browsers. Back and Next (or the arrow keys) let them look
around, and so does moving a slider themselves; **Rejoin live** brings them
back to you. They cannot change anything.

Followers hold only what you have shown: the slides you have been on
and, on each, only what has come on so far. A quiz answer that comes in
on a click reaches them on that click, and Back and Next reach only the
slides already shown. In the editor a slide counts as shown, but
anything on it with a click-build stays back until you present it. (A
box built bullet by bullet goes whole once its first bullet is on.) On
the follow link in the Links tab, **Followers can look ahead at slides
not shown yet** gives them the whole presentation instead, and **Start
again** clears what has been shown, for giving the lecture again.

What a follower's browser holds can be read, so the server never sends
a follower your speaker notes, hidden slides or the other versions of a
slide, anyone else's comments, or the list of changes. Nothing else of
your computer is sent: only which slide of this presentation you are
on, how far its clicks have gone, where your pointer is over the slide,
and the sliders you moved on it with what the code made. When this
presentation is not on your screen, followers see that you are not
showing it.

**Live / Paused**, beside Present, says whether followers see you now.
Red **Live**: they follow what you show. Click it for **Paused**: they
see a paused screen and are sent nothing (no slides, no changes, no
pointer) until you click it again, when they catch up with where you
are. Someone opening the link while it is paused gets the presentation
as it was when you paused. Paused stays paused if the server restarts.
**Pause sharing** under People does the same.

On the follow link in the Links tab, **Followers can comment and chat**
turns their comments and chat on or off, and **Mute followers** keeps
their messages from counting as new for you.

In the chat, anyone can choose **Only to the host**: the question goes
to you (and other admins) alone. While you present, your live panel
stays off the slide, so read the chat elsewhere:

- **Open chat in a new window** (the Chat tab): a chat page in its own
  window, to put on another screen.
- **Copy chat link for another computer** (the Chat tab): open it on a
  laptop or tablet beside you. It is an admin link, so keep it to
  yourself.

### Presenting from another computer

When the computer at the lectern is not the one you shared from (a
lecture theatre's own computer, say), make a **Present** link in the
Links tab and open it on the lectern computer. When that computer
presents, the followers follow it: its slides, its clicks and its
pointer. One computer presents at a time. The computer you shared from
says, in the Live pill and under **People**, which computer the
followers follow; moving around in its editor pulls nobody away.
**Take control** (under People) brings the followers back to the
computer you shared from; starting to present on either computer does
the same for that computer. If the presenting computer closes the
presentation, it keeps control for a minute (a reload, a dropped
connection) and then lets go. A Present link needs a server from build
1417 or later; the Servers page says when a server is out of date.

The chat page plays a short sound for each new message (click the page
once to allow it). In the editor the sound is off unless you turn it on,
since the presenting computer's speakers may be the room's.

**Copies off** stops Download, Print, Export and Duplicate for everyone
but admins, and a browser forgets its copy when it loses the link. It
can't stop a screenshot.

## What "prototype" means here

- Only what changed is sent, a moment after the change (words as they
  are typed), and each picture goes to the server once. A change someone
  else makes to the slide whose box you are typing in waits until you
  leave the box, then lands.
- Two people editing different slides, different boxes on one slide, or
  different parts of the same box's words, both keep their changes. Two
  edits to the same words: the last save wins. Who is on which slide
  shows as initials on its thumbnail.
- Whoever shared a presentation can change who can open it, which signs
  everyone else out.
- The server holds whole presentations, figures and all, as JSON files in
  its data folder. Anyone who can read that folder can read them.
