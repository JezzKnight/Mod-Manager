import { copyFile, mkdir, readdir } from 'node:fs/promises'
import { constants } from 'node:fs'
import path from 'node:path'

const dest = 'dist/portable'
await mkdir(dest, { recursive: true })
await copyFile('src-tauri/target/release/mod-manager.exe', path.join(dest, 'MOD Manager.exe'))

// Only copy optional PNG portraits. Never package local configuration, mods, or previews.
for (const id of ['ZMD', 'MC', 'ZZZ', 'SR', 'YS']) {
  const source = path.join('resources/icons', id)
  const target = path.join(dest, source)
  await mkdir(target, { recursive: true })
  const files = await readdir(source, { withFileTypes: true }).catch((error) => {
    if (error.code === 'ENOENT') return []
    throw error
  })
  for (const entry of files) {
    if (!entry.isFile() || !/\.png$/i.test(entry.name)) continue
    await copyFile(
      path.join(source, entry.name),
      path.join(target, entry.name),
      constants.COPYFILE_EXCL,
    ).catch((error) => {
      if (error.code !== 'EEXIST') throw error
    })
  }
}
console.log('便携版已生成于', path.resolve(dest))
