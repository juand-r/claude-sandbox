// Which files of data/ lie in which pack: {name of the pack: 'path path ...'}, or null.  tools/release.mjs writes this line for the page on claude.ai,
// which gives no binary files to visitors and holds at most 512 files.  Without packs every file is loaded by itself.
export const PACKS = null;
