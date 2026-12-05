/**
 * dsh-pet-watch · Host half.
 *
 * Manages one long-lived Python child process that captures the screen, asks a
 * vision model for one short line, and POSTs it to dsh-pet's /broadcast
 * endpoint so the pet says it in its bubble.
 *
 * Configuration is self-contained on purpose: the plugin owns its own
 * endpoint (/dsh-pet-watch/config) and its own JSON file, instead of relying on
 * the Plugins page to hand a ConfigPageForm down to the slot. That binding is
 * keyed by the settings namespace id, which for a bundle-inserted row is
 * `include:<name>` rather than the package name, so the page never supplied a
 * form. Owning the endpoint keeps the settings UI working regardless of how the
 * host names plugin namespaces.
 */
import { spawn } from 'node:child_process'
import { appendFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import http from 'node:http'
import { homedir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import Schema from 'schemastery'

const HERE = dirname(fileURLToPath(import.meta.url))

const CONFIG_DIR = join(homedir(), '.dsh', 'dsh-pet-watch')
const CONFIG_FILE = join(CONFIG_DIR, 'config.json')

/**
 * Schema of the bundle's own patch entry. Kept so a profile-level override
 * validates; the live values, however, come from CONFIG_FILE.
 */
export const Config = Schema.object({
  enable: Schema.boolean().default(true).description('启用桌宠陪看：关掉后不再截屏，也不会请求模型。'),
  intervalSec: Schema.number()
    .min(2)
    .max(600)
    .default(12)
    .description('采样间隔（秒）。越小越跟得上剧情，也越费钱；12 秒约每小时 5 分钱。'),
  petId: Schema.string().default('main').description('目标桌宠 id（dsh-pet 里配置的 id，默认 main）。'),
  persona: Schema.string()
    .role('textarea')
    .default('')
    .description('风格提示词。留空则使用内置的「桌面小鲸鱼」人设。'),
  maxSide: Schema.number()
    .min(480)
    .max(3840)
    .default(1280)
    .description('截图长边像素。越小越省 token，但画面细节会丢。'),
  model: Schema.string().default('deepseek-flash').description('用于看图的模型名，需支持图片输入。'),
  animCooldownSec: Schema.number()
    .min(0)
    .max(600)
    .default(25)
    .description('你点播 dsh-pet 动作后，陪看暂停多少秒不打扰。0 = 不避让。'),
  speakChance: Schema.number()
    .min(0)
    .max(100)
    .default(45)
    .description('每个采样点开口的概率（%）。100 = 每次都说话，45 = 大约一半的采样会说。'),
  maxSilenceSec: Schema.number()
    .min(0)
    .max(3600)
    .default(60)
    .description('最长沉默秒数：跳过太久就强制说一次。0 = 不限制（可能长时间沉默）。'),
  sceneAnims: Schema.boolean()
    .default(true)
    .description('按识别到的场景让桌宠播一段对应动作（游戏/写代码/看视频）。觉得吵可以关掉。'),
  gameAnims: Schema.boolean()
    .default(true)
    .description('只控制「玩游戏」这一种场景的动作。关掉后打游戏时只说话、不跳舞，其他场景不变。'),
  memoryRounds: Schema.number()
    .min(0)
    .max(20)
    .default(5)
    .description('记住最近说过几句话，避免重复。0 = 不记忆；每句约 30 token。'),
  danmakuPort: Schema.number()
    .min(1024)
    .max(65535)
    .default(7788)
    .description('弹幕桥接端口。浏览器扩展固定发到这里；改动后需同时改扩展配置。'),
})

const DEFAULTS = {
  enable: true,
  intervalSec: 12,
  petId: 'main',
  persona: '',
  maxSide: 1280,
  model: 'deepseek-flash',
  animCooldownSec: 25,
  speakChance: 45,
  maxSilenceSec: 60,
  sceneAnims: true,
  gameAnims: true,
  memoryRounds: 5,
  danmakuPort: 7788,
}

const NUMERIC_RANGE = {
  intervalSec: [2, 600],
  maxSide: [480, 3840],
  animCooldownSec: [0, 600],
  speakChance: [0, 100],
  maxSilenceSec: [0, 3600],
  memoryRounds: [0, 20],
  danmakuPort: [1024, 65535],
}

/** Accept only known keys, coerce to the declared types, clamp numeric ranges. */
function sanitize(patch) {
  const out = {}
  if (!patch || typeof patch !== 'object') return out
  for (const key of Object.keys(DEFAULTS)) {
    if (!Object.prototype.hasOwnProperty.call(patch, key)) continue
    const raw = patch[key]
    if (key === 'enable' || key === 'sceneAnims' || key === 'gameAnims') {
      out[key] = raw !== false
    } else if (NUMERIC_RANGE[key]) {
      const parsed = Number(raw)
      if (Number.isFinite(parsed)) {
        const [min, max] = NUMERIC_RANGE[key]
        out[key] = Math.min(max, Math.max(min, Math.round(parsed)))
      }
    } else {
      out[key] = String(raw == null ? '' : raw).slice(0, 4000)
    }
  }
  return out
}

function readStored() {
  try {
    const parsed = JSON.parse(readFileSync(CONFIG_FILE, 'utf8'))
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
}

function writeStored(value) {
  mkdirSync(CONFIG_DIR, { recursive: true })
  writeFileSync(CONFIG_FILE, JSON.stringify(value, null, 2), 'utf8')
}

/** Prefer the DSH-managed Python runtime, then fall back to PATH. */
function findPython() {
  const explicit = process.env.DSH_PET_WATCH_PYTHON
  if (explicit && existsSync(explicit)) return explicit

  const home = homedir()
  const candidates = [
    join(home, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'python.exe'),
    join(home, '.dsh', 'dsh-runtimes', 'dsh-primary-runtime', 'dependencies', 'python', 'bin', 'python3'),
  ]
  for (const candidate of candidates) {
    if (existsSync(candidate)) return candidate
  }
  return process.platform === 'win32' ? 'python' : 'python3'
}

function lineLogger(stream, prefix) {
  let buffer = ''
  return (chunk) => {
    buffer += String(chunk)
    const lines = buffer.split(/\r?\n/)
    buffer = lines.pop() ?? ''
    for (const line of lines) {
      if (line.trim()) stream.write(prefix + line + '\n')
    }
  }
}

function sendJson(res, status, obj) {
  const body = JSON.stringify(obj)
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  })
  res.end(body)
}

async function readBody(req) {
  const chunks = []
  for await (const chunk of req) chunks.push(chunk)
  return Buffer.concat(chunks).toString('utf8')
}

export const name = 'dsh-pet-watch'
export const inject = ['webServer', 'tools']

export function apply(ctx, config = {}) {
  let current = { ...DEFAULTS, ...config, ...readStored() }
  current = { ...current, ...sanitize(current) }

  const script = join(HERE, 'watch_loop.py')
  const python = findPython()

  let origin = ''
  try {
    origin = ctx.webServer.getOrigin()
  } catch (error) {
    console.warn('[dsh-pet-watch] webServer.getOrigin() failed: ' + error.message)
  }

  let child = null

  /**
   * Probe dsh-pet once. Its broadcast endpoint is a private route: if the
   * package is upgraded, removed, or renames the path, writes fail with a 404
   * that nobody sees. This turns that silence into a startup warning and a
   * health endpoint the settings page can render.
   */
  const checkPet = async () => {
    if (!origin) return { ok: false, reason: 'the host did not report a web origin' }
    try {
      const response = await fetch(origin + '/dsh-pet-7340/state', {
        signal: AbortSignal.timeout(4000),
      })
      if (!response.ok) {
        return { ok: false, reason: 'state endpoint returned HTTP ' + response.status }
      }
      const payload = await response.json()
      const pets = payload && payload.pets
      if (!pets || !pets[current.petId]) {
        return { ok: false, reason: 'pet "' + current.petId + '" is not in dsh-pet state' }
      }
      return { ok: true }
    } catch (error) {
      return { ok: false, reason: error instanceof Error ? error.message : String(error) }
    }
  }

  const stopChild = () => {
    if (child) {
      try {
        child.kill()
      } catch {
        /* already gone */
      }
      child = null
    }
  }

  const startChild = () => {
    stopChild()
    if (current.enable === false) {
      console.info('[dsh-pet-watch] disabled by config')
      return
    }
    if (!existsSync(script)) {
      console.warn('[dsh-pet-watch] watch_loop.py not found: ' + script)
      return
    }
    const args = [
      script,
      '--interval',
      String(current.intervalSec),
      '--pet',
      String(current.petId),
      '--max-side',
      String(current.maxSide),
      '--model',
      String(current.model),
      '--anim-cooldown',
      String(current.animCooldownSec),
      '--speak-chance',
      String(current.speakChance),
      '--max-silence',
      String(current.maxSilenceSec),
      '--scene-anims',
      current.sceneAnims === false ? '0' : '1',
      '--memory',
      String(current.memoryRounds),
      '--danmaku-port',
      String(current.danmakuPort),
      '--game-anims',
      current.gameAnims === false ? '0' : '1',
    ]
    if (origin) args.push('--base', origin)
    if (current.persona) args.push('--persona', String(current.persona))

    console.info('[dsh-pet-watch] starting (interval=' + current.intervalSec + 's)')
    const spawned = spawn(python, args, {
      stdio: ['ignore', 'pipe', 'pipe'],
      windowsHide: true,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
    })
    child = spawned
    spawned.stdout.on('data', lineLogger(process.stdout, '[dsh-pet-watch] '))
    spawned.stderr.on('data', lineLogger(process.stderr, '[dsh-pet-watch:err] '))
    spawned.on('error', (error) => {
      console.warn('[dsh-pet-watch] failed to spawn python: ' + error.message)
    })
    spawned.on('exit', (code, signal) => {
      if (child === spawned) child = null
      console.info('[dsh-pet-watch] child exited code=' + code + ' signal=' + signal)
    })
  }

  // Danmaku bridge: a fixed local port so the browser extension never has to
  // track DSH's changing web port. Observation only — nothing here triggers a
  // sample; the log is what we will read to choose thresholds.
  const danmakuLog = join(CONFIG_DIR, 'danmaku.jsonl')
  let danmakuServer = null
  let lastContext = null

  const stopDanmakuServer = () => {
    if (!danmakuServer) return
    try {
      danmakuServer.close()
    } catch {
      /* already closed */
    }
    danmakuServer = null
  }

  const startDanmakuServer = () => {
    stopDanmakuServer()
    mkdirSync(CONFIG_DIR, { recursive: true })
    const port = Number(current.danmakuPort) || 7788

    const server = http.createServer(async (req, res) => {
      res.setHeader('Access-Control-Allow-Origin', '*')
      res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS')
      res.setHeader('Access-Control-Allow-Headers', 'Content-Type')
      // Chrome refuses https-page -> loopback unless the preflight opts in.
      res.setHeader('Access-Control-Allow-Private-Network', 'true')

      if (req.method === 'OPTIONS') {
        res.writeHead(204)
        res.end()
        return
      }

      // Read the last page identity (GET) so the Python loop can learn who the
      // user is watching. Loopback only; nothing leaves the machine.
      if (req.method === 'GET' && req.url && req.url.startsWith('/dsh-pet-watch/context')) {
        res.writeHead(200, {
          'Content-Type': 'application/json',
          'Cache-Control': 'no-store',
          'Access-Control-Allow-Origin': '*',
        })
        res.end(JSON.stringify(lastContext || {}))
        return
      }

      if (req.method !== 'POST' || !req.url || !req.url.startsWith('/danmaku')) {
        res.writeHead(404)
        res.end()
        return
      }

      let payload = null
      try {
        payload = JSON.parse(await readBody(req))
      } catch {
        payload = null
      }

      if (payload && typeof payload === 'object') {
        // Keep the latest page identity so the watcher can learn who/what the
        // user is watching without owning a browser API.
        if (typeof payload.title === 'string' || typeof payload.url === 'string') {
          lastContext = {
            title: typeof payload.title === 'string' ? payload.title.slice(0, 200) : '',
            url: typeof payload.url === 'string' ? payload.url.slice(0, 300) : '',
            at: Date.now(),
          }
        }
        try {
          appendFileSync(
            danmakuLog,
            JSON.stringify({
              at: Date.now(),
              added: Number(payload.added) || 0,
              center: Number(payload.center) || 0,
              texts: Array.isArray(payload.texts) ? payload.texts.slice(0, 8).map(String) : [],
              url: typeof payload.url === 'string' ? payload.url.slice(0, 200) : '',
            }) + '\n',
          )
        } catch {
          /* logging must never break the bridge */
        }
      }

      res.writeHead(200, { 'Content-Type': 'application/json' })
      res.end('{"ok":true}')
    })

    server.on('error', (error) => {
      console.warn('[dsh-pet-watch] danmaku bridge on ' + port + ' failed: ' + error.message)
    })
    server.listen(port, '127.0.0.1', () => {
      console.info('[dsh-pet-watch] danmaku bridge listening on 127.0.0.1:' + port)
    })
    danmakuServer = server
  }

  ctx.effect(() => {
    startDanmakuServer()
    return () => stopDanmakuServer()
  })

  // Lets an agent surface something through the pet, with no extra plumbing.
  ctx.effect(() =>
    ctx.tools.register({
      name: 'pet_say',
      description:
        'Make the desktop pet say one line in its bubble. Use it to surface a reminder or a result without making the user switch windows.',
      parameters: {
        type: 'object',
        properties: {
          text: {
            type: 'string',
            description: 'The line to show in the bubble. Keep it short, under ~40 characters.',
          },
        },
        required: ['text'],
        additionalProperties: false,
      },
      output: {
        schema: {
          type: 'object',
          properties: {
            ok: { type: 'boolean' },
            detail: { type: 'string' },
          },
          required: ['ok'],
          additionalProperties: false,
        },
        render: (_args, value) => [{ type: 'text', text: JSON.stringify(value) }],
      },
      async execute(args) {
        const text = String((args && args.text) || '').trim()
        if (!text) return { ok: false, detail: 'empty text' }
        if (!origin) return { ok: false, detail: 'no web origin' }
        try {
          const response = await fetch(
            // `surface` is mandatory on dsh-pet 0.4.x; `any` covers whatever
            // display mode the target pet is configured for.
            origin +
              '/dsh-pet-7340/broadcast?pet=' +
              encodeURIComponent(current.petId) +
              '&surface=any',
            {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ text }),
              signal: AbortSignal.timeout(5000),
            },
          )
          const payload = await response.json().catch(() => ({}))
          const ok = response.ok && payload && payload.ok === true
          return { ok, detail: ok ? 'shown' : JSON.stringify(payload).slice(0, 160) }
        } catch (error) {
          return { ok: false, detail: error instanceof Error ? error.message : String(error) }
        }
      },
    }),
  )

  ctx.effect(() => {
    startChild()
    return () => stopChild()
  })

  ctx.effect(() => {
    checkPet().then((status) => {
      if (status.ok) {
        console.info('[dsh-pet-watch] dsh-pet reachable')
      } else {
        console.warn(
          '[dsh-pet-watch] dsh-pet NOT reachable (' +
            status.reason +
            '): bubble writes will fail silently until it is installed again',
        )
      }
    })
  })

  ctx.effect(() =>
    ctx.webServer.register({
      kind: 'prefix',
      path: '/dsh-pet-watch',
      handler: async (req, res) => {
        try {
          const url = new URL(req.url || '/', 'http://localhost')
          if (url.pathname === '/dsh-pet-watch/health') {
            const status = await checkPet()
            return sendJson(res, status.ok ? 200 : 503, status)
          }
          if (url.pathname !== '/dsh-pet-watch/config') {
            return sendJson(res, 404, { error: 'not found' })
          }
          if (req.method === 'GET') {
            return sendJson(res, 200, { config: current })
          }
          if (req.method === 'POST') {
            const raw = await readBody(req)
            let patch
            try {
              patch = JSON.parse(raw || '{}')
            } catch {
              return sendJson(res, 400, { error: 'invalid json' })
            }
            current = { ...current, ...sanitize(patch) }
            writeStored(current)
            startChild()
            return sendJson(res, 200, { ok: true, config: current })
          }
          return sendJson(res, 405, { error: 'method not allowed' })
        } catch (error) {
          return sendJson(res, 500, { error: error instanceof Error ? error.message : String(error) })
        }
      },
    }),
  )
}
