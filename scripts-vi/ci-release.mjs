#!/usr/bin/env node
// ci-release.mjs — tính version kế tiếp và phát hành bản Clash Verge tiếng Việt lên GitHub.
//
// Lệnh:
//   node scripts-vi/ci-release.mjs plan [upstreamTag]
//   node scripts-vi/ci-release.mjs set-version <version>
//   node scripts-vi/ci-release.mjs publish <version> <upstreamTag>
//
// Biến môi trường: GITHUB_REPOSITORY, GH_TOKEN (tự có trên runner), APP_DIR (mặc định "app"),
//                  NSIS_DIR (mặc định "$APP_DIR/target/release/bundle/nsis"), STATE_FILE

import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

const REPO = process.env.GITHUB_REPOSITORY
const UPSTREAM = process.env.UPSTREAM_REPO || 'clash-verge-rev/clash-verge-rev'
const APP_DIR = process.env.APP_DIR || 'app'
const NSIS_DIR = process.env.NSIS_DIR || path.join(APP_DIR, 'target/release/bundle/nsis')
const STATE_FILE = process.env.STATE_FILE || 'state/last-upstream.txt'

if (!REPO) throw new Error('Missing GITHUB_REPOSITORY')

const gh = (args) =>
  execFileSync('gh', args, { encoding: 'utf8', env: process.env }).trim()

const parse = (value) => {
  const m = /^v?(\d+)\.(\d+)\.(\d+)/.exec((value || '').trim())
  return m ? m.slice(1).map(Number) : null
}
const cmp = (a, b) => {
  for (let i = 0; i < 3; i += 1) if (a[i] !== b[i]) return a[i] - b[i]
  return 0
}
const fmt = (p) => p.join('.')
const bumpPatch = (p) => [p[0], p[1], p[2] + 1]

function output(values) {
  const lines = Object.entries(values)
    .map(([k, v]) => `${k}=${v}`)
    .join('\n')
  if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, `${lines}\n`)
  console.log(lines)
}

const latestUpstreamTag = () =>
  gh(['api', `repos/${UPSTREAM}/releases/latest`, '--jq', '.tag_name'])

function publishedVersions() {
  const out = gh([
    'release', 'list', '--repo', REPO, '--limit', '100',
    '--json', 'tagName', '--jq', '.[].tagName',
  ])
  return out
    .split('\n')
    .map((s) => parse(s))
    .filter(Boolean)
}

function plan() {
  const upstreamTag = (process.argv[3] || '').trim() || latestUpstreamTag()
  const lastBuilt = fs.existsSync(STATE_FILE) ? fs.readFileSync(STATE_FILE, 'utf8').trim() : ''

  if (lastBuilt && lastBuilt === upstreamTag) {
    console.log(`Upstream ${upstreamTag} đã được build trước đó -> bỏ qua.`)
    output({ skip: 'true', upstream_tag: upstreamTag, version: '', tag: '' })
    return
  }

  const upstreamVersion = parse(upstreamTag)
  if (!upstreamVersion) throw new Error(`Tag upstream không hợp lệ: ${upstreamTag}`)

  const published = publishedVersions()
  const maxPublished = published.reduce((m, v) => (!m || cmp(v, m) > 0 ? v : m), null)

  let next = upstreamVersion
  if (maxPublished && cmp(next, maxPublished) <= 0) next = bumpPatch(maxPublished)

  const version = fmt(next)
  console.log(`Upstream: ${upstreamTag} | Đã phát hành cao nhất: ${maxPublished ? 'v' + fmt(maxPublished) : 'chưa có'}`)
  console.log(`Version kế tiếp: ${version}`)
  output({ skip: 'false', upstream_tag: upstreamTag, version, tag: `v${version}` })
}

function setVersion(version) {
  const edits = [
    [path.join(APP_DIR, 'package.json'), /^(\s*)"version"\s*:\s*"[^"]+"/m],
    [path.join(APP_DIR, 'src-tauri/tauri.conf.json'), /^(\s*)"version"\s*:\s*"[^"]+"/m],
    [path.join(APP_DIR, 'Cargo.toml'), /^version\s*=\s*"[^"]+"/m],
    [path.join(APP_DIR, 'src-tauri/Cargo.toml'), /^version\s*=\s*"[^"]+"/m],
  ]

  for (const [file, re] of edits) {
    if (!fs.existsSync(file)) {
      console.log(`bỏ qua (không có): ${file}`)
      continue
    }
    const before = fs.readFileSync(file, 'utf8')
    const after = before.replace(re, (match, indent) =>
      match.trimStart().startsWith('"') ? `${indent}"version": "${version}"` : `version = "${version}"`,
    )
    if (after !== before) {
      fs.writeFileSync(file, after)
      console.log(`version=${version} -> ${file}`)
    }
  }
}

function publish(version, upstreamTag) {
  const tag = `v${version}`
  const files = fs.readdirSync(NSIS_DIR)
  const exeName = files.find((f) => /_x64-setup\.exe$/.test(f))
  if (!exeName) throw new Error(`Không thấy installer *_x64-setup.exe trong ${NSIS_DIR}`)
  const exePath = path.join(NSIS_DIR, exeName)
  const sigPath = `${exePath}.sig`
  if (!fs.existsSync(sigPath)) {
    throw new Error(`Thiếu ${exeName}.sig — kiểm tra secret TAURI_SIGNING_PRIVATE_KEY / _PASSWORD`)
  }
  const signature = fs.readFileSync(sigPath, 'utf8').trim()
  const notes = `Bản Clash Verge tiếng Việt (vi-patch), dựa trên upstream ${upstreamTag}.\n\nCài tự động qua Clash Verge > Cài đặt > Kiểm tra cập nhật.`

  let releaseExists = true
  try {
    gh(['release', 'view', tag, '--repo', REPO])
  } catch {
    releaseExists = false
  }

  if (releaseExists) {
    gh(['release', 'upload', tag, exePath, sigPath, '--repo', REPO, '--clobber'])
  } else {
    gh([
      'release', 'create', tag, exePath, sigPath, '--repo', REPO,
      '--title', `Clash Verge ${version} (tiếng Việt)`, '--notes', notes,
    ])
  }

  // GitHub đổi tên asset (space -> dấu chấm) nên phải lấy tên thật
  const assetNames = gh(['release', 'view', tag, '--repo', REPO, '--json', 'assets', '--jq', '.assets[].name'])
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean)
  const assetName = assetNames.find((n) => /_x64-setup\.exe$/.test(n))
  if (!assetName) throw new Error('Không tìm thấy asset *_x64-setup.exe trên release')

  const url = `https://github.com/${REPO}/releases/download/${tag}/${encodeURIComponent(assetName)}`
  const manifest = {
    name: tag,
    notes,
    pub_date: new Date().toISOString(),
    platforms: {
      'windows-x86_64': { signature, url },
      'windows-x86_64-nsis': { signature, url },
    },
  }
  const manifestPath = path.resolve('update.json')
  fs.writeFileSync(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`)

  let updaterExists = true
  try {
    gh(['release', 'view', 'updater', '--repo', REPO])
  } catch {
    updaterExists = false
  }
  if (!updaterExists) {
    gh([
      'release', 'create', 'updater', '--repo', REPO,
      '--title', 'Auto-update channel (tiếng Việt)',
      '--notes', 'Manifest cập nhật cho bản tiếng Việt',
    ])
  }
  gh(['release', 'upload', 'updater', manifestPath, '--repo', REPO, '--clobber'])

  fs.mkdirSync(path.dirname(STATE_FILE), { recursive: true })
  fs.writeFileSync(STATE_FILE, `${upstreamTag}\n`)

  console.log(`Đã phát hành ${tag} | asset=${assetName}`)
  console.log(`Manifest: https://github.com/${REPO}/releases/download/updater/update.json`)
}

const [command, ...rest] = process.argv.slice(2)
switch (command) {
  case 'plan':
    plan()
    break
  case 'set-version':
    if (!rest[0]) throw new Error('Thiếu <version>')
    setVersion(rest[0])
    break
  case 'publish':
    if (!rest[0] || !rest[1]) throw new Error('Thiếu <version> <upstreamTag>')
    publish(rest[0], rest[1])
    break
  default:
    throw new Error(`Lệnh không hợp lệ: ${command}`)
}

