// Keep the original share image. Generate only missing sizes or replaced covers.
const {readFileSync, mkdirSync} = require('node:fs');
const {join, dirname} = require('node:path');
const sharp = require('sharp');
const {root, stage, items} = JSON.parse(readFileSync(0,'utf8'));
async function generate() {
  for (const {src, dest, width, quality, staged} of items) {
    const out = join(stage,dest);
    mkdirSync(dirname(out), {recursive:true});
    await sharp(join(staged ? stage : root,src)).resize({width,withoutEnlargement:true})
      .webp({quality}).toFile(out);
  }
}
generate().catch(err=>{console.error(err);process.exitCode=1;});
