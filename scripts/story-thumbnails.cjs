// Build responsive list images, retaining the full-size PNGs for sharing.
const {readFileSync, existsSync, mkdirSync} = require('node:fs');
const {join, dirname} = require('node:path');
const sharp = require('sharp');
const {root, stage, items} = JSON.parse(readFileSync(0,'utf8'));
async function generate() {
  for (const {src, dest} of items) {
    const input = existsSync(join(stage,src)) ? join(stage,src) : join(root,src);
    const out = join(stage,dest);
    mkdirSync(dirname(out), {recursive:true});
    await sharp(input).resize({width:640,withoutEnlargement:true}).webp({quality:83}).toFile(out);
  }
}
generate().catch(err=>{console.error(err);process.exitCode=1;});
