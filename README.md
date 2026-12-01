# xlink

Read a public X or Twitter post in your terminal using the public FxTwitter API.
It prints the author, date, text, quotes and a media summary in plain text.
You can also save photos, sample video frames or extract audio for local review.

## Install and use

Requires Python 3.9+. For media options, install FFmpeg with `libmp3lame` support
and its companion `ffprobe`. Text reads use the Python standard library.

```sh
mkdir -p "$HOME/.local/bin"
install -m 755 xlink "$HOME/.local/bin/xlink"
xlink 'https://x.com/example/status/123456789'
xlink --frames 5 --audio --output-dir ./captures 'https://x.com/example/status/123456789'
```

Put `$HOME/.local/bin` on your `PATH`, or use the full path. Replace the example
URLs with actual post URLs. You can pass several URLs in one call. A failed read
or extraction is reported on stderr, and the command returns a nonzero status
after attempting all supplied URLs.

`--frames N` with a positive N saves attached photos and samples N JPEG frames
per supported video or animated GIF. `--audio` saves the first audio track as
an MP3 when present. Original video downloads are kept. Each capture goes
into a fresh subdirectory of `./xlink-media`, or the directory chosen with
`--output-dir`.

## Limits

- Takes direct status URLs and sends the handle and post ID to the independent
  [FxTwitter API](https://docs.fxembed.com/api/introduction/). It uses no X account
  or cookies. Public posts can still be unavailable because of service changes,
  rate limits or upstream restrictions.
- Reads individual posts. Quote text and a short article metadata excerpt are
  included when the API provides them. It does not fetch threads, quoted media
  or full articles.
- Media capture supports direct images and MP4s on X's media CDN. Redirects,
  streaming playlists and other media sources are outside its scope. Silent
  clips and animated GIFs may have no audio track. Very short clips can yield
  fewer frames than requested. Large media can take time and disk space.
- Run `python3 -B -m unittest discover -s tests -v` with FFmpeg installed.
  Tests use synthetic fixtures and do real frame and audio extraction offline.

Released under the MIT License.
