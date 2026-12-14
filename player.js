'use strict'
;(() => {
  const $ = id => document.getElementById(id)
  const {magnification, story, media} = JSON.parse($('timing').textContent)
  const video = $('print'), stage = $('stage'), ruler = $('magnify')
  const fps = 60, frames = magnification.length - 1, duration = frames / fps
  const segment = 2, count = duration / segment
  const last = duration - 1 / fps
  const MSE = window.MediaSource || window.ManagedMediaSource
  const supports = track => MSE?.isTypeSupported?.(track.codec) && location.protocol !== 'file:'
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x))
  const floor = time => Math.floor(time / duration)
  const inLap = time => time - floor(time) * duration
  const timecode = time => Math.floor(time / 60) + ':' + String(Math.floor(time % 60)).padStart(2, '0')
  const fmt = new Intl.NumberFormat('en-US', {maximumSignificantDigits: 4})
  const ticks = [...document.querySelectorAll('#stops button')]
  const labels = ticks.map(button => button.textContent)
  const narrow = matchMedia('(max-width:530px)')
  const exponent = n => '10' + String(n).replace(/[0-9]/g, i => '⁰¹²³⁴⁵⁶⁷⁸⁹'[i]) + '×'
  let stream = null, nativePass = 0, lap = 0, repeated = true
  let stopAt = Infinity, atEnd = false, previous = -1, notes = false
  let timer, spinner, scrub = false, grabbing = false, resume = false, quality = 'hd'
  let nativeCaptions

  // Pin the opening packets in memory, even on a slow connection.
  // Other segments can be read again from the HTTP cache.
  const hot = new Map()
  let entireHD
  function cache(key, data) {
    hot.set(key, data)
    if (hot.size > 10) {
      for (const id of hot.keys()) {
        if (!id.endsWith('/0') && !id.endsWith('/-1')) {
          hot.delete(id)
          break
        }
      }
    }
    return data
  }

  async function part(q, index, signal) {
    const key = q + '/' + index
    if (hot.has(key)) return hot.get(key)
    const track = media[q]
    const options = {signal, cache: 'force-cache'}
    let path, start, end
    if (track.file) {
      // The HD movie doubles as the direct-play version. Request only the
      // complete MP4 boxes needed by this part of the timeline.
      start = track.cuts[index + 1]
      end = track.cuts[index + 2]
      if (entireHD) return entireHD.slice(start, end)
      options.headers = {Range: 'bytes=' + start + '-' + (end - 1)}
      path = track.file
    } else {
      path = track.folder + '/' + (index < 0 ? 'init.mp4' : String(index).padStart(2, '0') + '.m4s')
    }
    const result = await fetch(path, options)
    if (!result.ok) throw Error(path + ' returned HTTP ' + result.status)
    const data = await result.arrayBuffer()
    if (track.file && result.status === 200) {
      if (data.byteLength < track.cuts.at(-1)) throw Error('Incomplete movie')
      entireHD = data
      return data.slice(start, end)
    }
    if (track.file && data.byteLength !== end - start) throw Error('Incomplete segment')
    return cache(key, data)
  }

  // Each packet has a timestamp on a single, always advancing timeline.
  // A lap contains 4,320 video frames and 3,375 AAC packets at 48 kHz.
  // Appending the next lap ahead of the playhead keeps both decoders running.
  class Reel {
    constructor(q, time) {
      this.q = q
      this.pending = time
      this.source = new MSE()
      this.url = URL.createObjectURL(this.source)
      this.loaded = new Set()
      this.source.addEventListener('sourceopen', () => this.open(), {once: true})
    }
    close() {
      this.closed = true
      this.request?.abort()
      URL.revokeObjectURL(this.url)
    }
    async read(index) {
      const request = this.request = new AbortController()
      this.fetching = index
      for (let attempt = 0; ; attempt++) {
        const alarm = setTimeout(() => request.abort('timeout'), 18000)
        try {
          return await part(this.q, index, request.signal)
        } catch (e) {
          if (attempt || request.signal.aborted) throw e
          await new Promise(resolve => setTimeout(resolve, 300))
        } finally {
          clearTimeout(alarm)
        }
      }
    }
    change(action) {
      const b = this.buffer
      return new Promise((resolve, reject) => {
        function done(event) {
          for (const type of ['updateend','error','abort']) b.removeEventListener(type, done)
          if (event?.type === 'updateend') resolve()
          else reject(event || Error('Decoder stopped'))
        }
        for (const type of ['updateend','error','abort']) b.addEventListener(type, done)
        try { action(b) } catch (error) { done(error) }
      })
    }
    async open() {
      try {
        this.buffer = this.source.addSourceBuffer(media[this.q].codec)
        const init = await this.read(-1)
        if (this.closed) return
        await this.change(b => b.appendBuffer(init))
        // A finite window keeps the entire current lap seekable, including
        // places that the browser has not downloaded yet.
        this.source.duration = (floor(this.pending) + 2) * duration
        this.ready = true
        const destination = this.pending
        this.pending = null
        this.seek(destination)
      } catch (e) { this.fail(e) }
    }
    fail(e) {
      if (this.closed || stream !== this) return
      console.warn('Streaming interrupted', e)
      const t = position(), playing = !video.paused
      if (this.q === 'uhd') startStream('hd', t, playing)
      else direct(t, playing)
    }
    seek(time) {
      if (!this.ready) { this.pending = time; return }
      const target = Math.floor(time / segment) % count
      if (this.fetching >= 0 && this.fetching !== target && !this.busyAppend) {
        this.request?.abort()
      }
      if (video.currentTime !== time) video.currentTime = time
      this.pump()
    }
    async trim(before, all = false) {
      if (!this.loaded.size || !this.buffer.buffered.length) {
        this.loaded.clear()
        return
      }
      const cut = all ? Infinity : before * segment - 0.07
      if (cut <= 0) return
      await this.change(b => b.remove(0, cut))
      for (const i of this.loaded) if (all || i < before) this.loaded.delete(i)
    }
    async pump() {
      if (this.running || !this.ready || this.closed) return
      this.running = true
      try {
        while (!this.closed) {
          const index = Math.floor(video.currentTime / segment)
          const horizon = (floor(video.currentTime + 12) + 2) * duration
          if (this.source.duration < horizon) this.source.duration = horizon
          // AAC packets can end just before a video keyframe. Bring in the
          // next fragment for a paused seek at the very end of a GOP.
          const pausedCount = video.currentTime % segment > segment - .18 ? 2 : 1
          const lookahead = video.paused ? pausedCount : this.q === 'hd' ? 6 : 4
          if (this.loaded.size && !this.loaded.has(index) && !this.loaded.has(index - 1)) {
            await this.trim(0, true)
            continue
          }
          if (Math.min(...this.loaded) < index - (this.q === 'hd' ? 5 : 3)) {
            await this.trim(index - 2)
            continue
          }
          let next = index
          while (this.loaded.has(next)) next++
          // Decode one extra keyframe even with Loop off. Otherwise the
          // decoder can hold the final B-frames waiting for more input.
          if (next >= index + lookahead || next * segment > stopAt) return
          let data
          try { data = await this.read(next % count) }
          catch (e) {
            if (e?.name === 'AbortError' && !this.closed) continue
            throw e
          }
          if (this.closed) return
          const current = Math.floor(video.currentTime / segment)
          if (next < current || next > current + lookahead || next * segment > stopAt) continue
          this.busyAppend = true
          try {
            await this.change(b => {
              b.timestampOffset = Math.floor(next / count) * duration
              b.appendBuffer(data)
            })
          } catch (e) {
            if (e.name !== 'QuotaExceededError' || Math.min(...this.loaded) >= index) throw e
            await this.trim(index)
            continue
          } finally {
            this.busyAppend = false
          }
          this.loaded.add(next)
        }
      } catch (e) { this.fail(e) }
      finally { this.running = false }
    }
  }

  function position() {
    return stream ? (stream.pending ?? video.currentTime) : nativePass * duration + Math.min(video.currentTime,last)
  }
  function announceResolution(q) {
    quality = q
    $('quality').setAttribute('aria-pressed', String(q === 'uhd'))
    document.querySelector('.am-head').dataset.format = (q === 'uhd' ? '4K' : '1080P') + '   /   60 FPS   /   72 SEC'
  }
  function direct(time = 0, play = false) {
    stream?.close()
    stream = null
    nativePass = floor(time)
    video.controls = true
    video.loop = repeated
    video.disableRemotePlayback = false
    $('overlay').hidden = true
    announceResolution('hd')
    if (!video.getAttribute('src')?.endsWith(media.hd.file)) video.src = media.hd.file
    if (time) video.currentTime = inLap(time)
    if (play) video.play().catch(() => {})
    show(time, true)
  }
  function startStream(q, time, play) {
    stream?.close()
    const speed = video.playbackRate
    announceResolution(q)
    video.loop = false
    video.controls = false
    video.disableRemotePlayback = true
    $('quality').hidden = !supports(media.uhd)
    $('overlay').hidden = false
    stream = new Reel(q, time)
    video.preload = 'auto'
    video.src = stream.url
    video.defaultPlaybackRate = speed
    video.playbackRate = speed
    show(time, true)
    if (play) video.play().catch(() => {})
  }

  function mark() {
    ticks.forEach((button, i) => {
      const z = 12 * lap + Number(button.dataset.z)
      button.textContent = lap || (narrow.matches && i) ? exponent(z) : labels[i]
      button.setAttribute('aria-label', 'Seek to 10 to the power of ' + z + ' times magnification')
    })
    $('surface').hidden = !lap
  }
  function caption(t) {
    const full = document.fullscreenElement === stage || !!video.webkitDisplayingFullscreen
    let words = ''
    for (const [at, text] of story) {
      if (at > t) break
      words = text
    }
    for (const box of [$('note'), $('subtitle')]) {
      if (box.textContent !== words) box.textContent = words
    }
    $('subtitle').hidden = !notes || !full || !words
    $('note').hidden = !notes || full
    if (nativeCaptions) nativeCaptions.mode = notes && (document.fullscreenElement === video || video.webkitDisplayingFullscreen) ? 'showing' : 'disabled'
  }
  function show(time, force = false) {
    if (!Number.isFinite(time)) return
    const absolute = Math.max(0, Math.floor(time * fps + .0001))
    if (previous === absolute && !force) return
    if (absolute > 0 && previous <= 0) $('start').style.display = 'none'
    previous = absolute
    const k = absolute % frames, n = Math.floor(absolute / frames)
    if (n !== lap) { lap = n; mark() }
    const z = magnification[k], order = Math.floor(z)
    const value = lap ? fmt.format(10 ** (z - order)) + ' · ' + exponent(order + 12 * lap) : fmt.format(10 ** z) + '×'
    if (!scrub) ruler.value = z
    $('axis').style.setProperty('--pos', 100 * z / 12 + '%')
    ruler.setAttribute('aria-valuetext', value)
    $('scale').textContent = value
    if (!grabbing) $('seek').value = k
    $('seek').style.setProperty('--at', 100 * k / (frames - 1) + '%')
    const stamp = timecode(k / fps)
    if ($('now').textContent !== stamp) $('now').textContent = stamp
    $('seek').setAttribute('aria-valuetext',stamp + ' of 1:12')
    if (notes || force) caption(k / fps)
  }
  function go(seconds, pass = lap) {
    const t = pass * duration + clamp(seconds,0,last)
    atEnd = false
    stopAt = repeated ? Infinity : (pass + 1) * duration
    if (stream) stream.seek(t)
    else { nativePass = pass; video.currentTime = inLap(t) }
    show(t,true)
  }
  function scaleTo(z) {
    let a = 0, b = frames
    while (a < b) {
      const i = (a + b) >> 1
      if (magnification[i] < z) a = i + 1
      else b = i
    }
    if (a && z - magnification[a-1] < magnification[a] - z) a--
    go(a / fps)
  }
  function activity() {
    stage.classList.remove('idle')
    clearTimeout(timer)
    if (!video.paused) timer = setTimeout(() => stage.classList.add('idle'),2100)
  }
  function playing() {
    const on = !video.paused
    stage.classList.toggle('playing', on)
    $('play').setAttribute('aria-label', on ? 'Pause' : 'Play')
    $('hit').setAttribute('aria-label', on ? 'Pause Soundings' : 'Play Soundings')
    activity()
    if (on) stream?.pump()
    else show(position(),true)
  }
  function listen() {
    if (!video.paused) { video.pause(); return }
    if (atEnd || video.ended) go(0)
    video.play().catch(() => { playing() })
  }
  function fullscreen() {
    if (document.fullscreenElement) document.exitFullscreen()
    else if (stage.requestFullscreen) stage.requestFullscreen().catch(() => video.webkitEnterFullscreen?.())
    else video.webkitEnterFullscreen?.()
  }
  function volume() {
    const silent = video.muted || video.volume === 0
    stage.classList.toggle('muted',silent)
    $('sound').setAttribute('aria-label',silent ? 'Unmute' : 'Mute')
    $('volume').value = silent ? 0 : video.volume
    $('volume').style.setProperty('--at',100 * $('volume').value + '%')
  }
  function mute() {
    if (!video.volume) { video.volume = 1; video.muted = false }
    else video.muted = !video.muted
  }
  function toggleNotes() {
    notes = !notes
    for (const el of [$('notes'), $('cc')]) el.setAttribute('aria-pressed',String(notes))
    caption(inLap(position()))
  }
  function repeat() {
    repeated = !repeated
    $('repeat').setAttribute('aria-pressed', String(repeated))
    stopAt = repeated ? Infinity : (lap + 1) * duration
    if (!stream) video.loop = repeated
    stream?.pump()
  }
  function stop() {
    atEnd = true
    video.pause()
    const t = stopAt - 1 / fps
    if (stream) stream.seek(t)
    show(t,true)
  }
  function frame(time) {
    if (grabbing || scrub || video.seeking || video.paused) return
    if (!stream && repeated && previous >= 0 && previous % frames > frames - 20 && time < .32) nativePass++
    const t = stream ? time : time + nativePass * duration
    if (!repeated && t >= stopAt - 1 / fps - .000001) stop()
    else show(t)
  }

  $('play').onclick = listen
  $('hit').onclick = listen
  $('sound').onclick = mute
  $('expand').onclick = fullscreen
  $('quality').onclick = () => startStream(quality === 'hd' ? 'uhd' : 'hd', position(), !video.paused)
  $('volume').oninput = () => { video.muted = false; video.volume = +$('volume').value }
  $('notes').onclick = $('cc').onclick = toggleNotes
  $('half').onclick = () => {
    const half = video.playbackRate !== .5
    video.playbackRate = video.defaultPlaybackRate = half ? .5 : 1
    $('half').setAttribute('aria-pressed',String(half))
  }
  $('repeat').onclick = repeat
  $('surface').onclick = () => go(0,0)
  for (const button of ticks) button.onclick = () => scaleTo(+button.dataset.z)
  const cues = [6.05, 30.49, 34.4, 51.58]
  document.querySelectorAll('#panel-B .am-tl-title').forEach((label, i) => {
    const button = document.createElement('button')
    button.type = 'button'
    button.className = 'cue'
    button.textContent = label.textContent
    button.onclick = () => {
      go(cues[i])
      stage.scrollIntoView({block:'center'})
    }
    label.replaceChildren(button)
  })
  $('seek').oninput = () => go(+$('seek').value / fps)
  ruler.oninput = () => scaleTo(+ruler.value)
  for (const range of [ruler,$('seek')]) {
    range.addEventListener('pointerdown', () => {
      resume = !video.paused
      video.pause()
      if (range === ruler) scrub = true
      else grabbing = true
    })
    for (const event of ['pointerup','pointercancel','change','blur']) {
      range.addEventListener(event,() => {
        if (!grabbing && !scrub) return
        grabbing = scrub = false
        show(position(),true)
        if (resume) video.play().catch(() => {})
        resume = false
      })
    }
  }
  for (const e of ['pointermove','pointerdown','focusin']) stage.addEventListener(e,activity)
  for (const button of stage.querySelectorAll('button')) button.addEventListener('click',e=>{ if (e.detail) button.blur() })
  for (const e of ['play','pause']) video.addEventListener(e,playing)
  for (const e of ['seeking','seeked','timeupdate','playing','waiting']) video.addEventListener(e,() => {
    if (stream) stream.pump()
    if (!video.requestVideoFrameCallback) frame(video.currentTime)
    if (e === 'seeked') show(position(),true)
    if (e === 'waiting' && !repeated && position() >= stopAt - .12) stop()
  })
  video.addEventListener('waiting',() => {
    clearTimeout(spinner)
    spinner = setTimeout(() => { if (!video.paused && video.readyState < 3) $('busy').hidden = false },350)
  })
  for (const e of ['playing','pause','canplay']) video.addEventListener(e,() => { clearTimeout(spinner); $('busy').hidden = true })
  video.addEventListener('volumechange',volume)
  video.addEventListener('error', () => {
    if (!video.error) return
    if (stream) stream.fail(video.error)
    else $('unavailable').hidden = false
  })
  for (const event of ['fullscreenchange','webkitbeginfullscreen','webkitendfullscreen']) {
    const target = event === 'fullscreenchange' ? document : video
    target.addEventListener(event,() => { caption(inLap(position())); activity() })
  }
  if (video.requestVideoFrameCallback) {
    const tick = (now,metadata) => {
      frame(metadata.mediaTime)
      video.requestVideoFrameCallback(tick)
    }
    video.requestVideoFrameCallback(tick)
  }
  function step(delta) {
    video.pause()
    go((Math.round(inLap(position())*fps) + delta) / fps)
  }
  document.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return
    if (e.key === ' ' && e.target.matches('button,input,video[controls]')) return
    if (e.target.matches('input') && ['ArrowLeft','ArrowRight','Home','End'].includes(e.key)) return
    const actions = {
      ' ':listen, k:listen, n:toggleNotes, l:repeat, f:fullscreen, m:mute,
      ',':()=>step(-1), '.':()=>step(1),
      home:()=>go(0,0), end:()=>go(last),
      arrowleft:()=>go(inLap(position())-5), arrowright:()=>go(inLap(position())+5)
    }
    const key = e.key.toLowerCase()
    if (Object.hasOwn(actions,key)) { e.preventDefault(); actions[key](); activity() }
  })
  if (window.VTTCue && video.addTextTrack) {
    nativeCaptions = video.addTextTrack('subtitles','Story notes','en')
    nativeCaptions.mode = 'hidden'
    story.forEach(([start,words],i)=>{
      if (words) nativeCaptions.addCue(new VTTCue(start,story[i+1]?.[0] ?? duration,words))
    })
    nativeCaptions.mode = 'disabled'
  }
  narrow.addEventListener('change',mark)
  mark()
  volume()
  if (supports(media.hd)) startStream('hd',0,false)
  else direct()
})()
