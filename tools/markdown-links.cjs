const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const { parsers } = require('prettier/parser-markdown');

const isMarkdown = (file) => /\.md$/i.test(file);
const hasScope = (file) =>
  !file.includes('/') || /^(?:docs|apps|\.agents|\.github)\//.test(file);

function sourceFiles(root) {
  function list(args) {
    const output = execFileSync('git', ['ls-files', '-z', ...args], {
      cwd: root,
      encoding: 'utf8',
    });
    return output.split('\0').filter(Boolean);
  }
  const tracked = list(['--cached']).filter((file) => hasScope(file));
  const additions = list([
    '--others',
    '--exclude-standard',
    '--',
    'docs',
    'apps',
    '.agents',
  ]);
  return [...new Set([...tracked, ...additions])].filter(isMarkdown).sort();
}

function contents(node) {
  if (node.type === 'text' || node.type === 'inlineCode') return node.value;
  if (node.type === 'image' || node.type === 'imageReference')
    return node.alt || '';
  return node.children?.map(contents).join('') || '';
}

function markdownDocument(markdown) {
  const headings = new Set();
  const anchors = new Set();
  const links = [];
  function visit(node) {
    if (node.type === 'heading') {
      const base = contents(node)
        .trim()
        .toLowerCase()
        .replace(/[^\p{L}\p{N}\p{M}\s_-]/gu, '')
        .replace(/\s/g, '-');
      let slug = base;
      for (let suffix = 1; headings.has(slug); suffix += 1) {
        slug = `${base}-${suffix}`;
      }
      headings.add(slug);
      anchors.add(slug);
    }
    const line = node.position?.start.line || 1;
    if (['definition', 'image', 'link'].includes(node.type)) {
      links.push({ url: node.url, line });
    }
    if (node.type === 'html') {
      const html = node.value.replace(/<!--[\s\S]*?-->/g, '');
      for (const match of html.matchAll(/<[a-z][a-z0-9]*\b[^>]*>/gi)) {
        for (const [, attribute, , value] of match[0].matchAll(
          /\s(id|name|href|src)\s*=\s*(["'])(.*?)\2/gi
        )) {
          if (/^(?:id|name)$/i.test(attribute)) anchors.add(value);
          else links.push({ url: value, line });
        }
      }
    }
    node.children?.forEach(visit);
  }
  visit(parsers.markdown.parse(markdown, {}, {}));
  return { anchors, links };
}

function auditLinks(root, files = sourceFiles(root)) {
  const parsed = new Map();
  const directories = new Map();
  const findings = [];
  function document(file) {
    if (!parsed.has(file)) {
      parsed.set(
        file,
        markdownDocument(fs.readFileSync(path.join(root, file), 'utf8'))
      );
    }
    return parsed.get(file);
  }
  function exists(file) {
    let current = root;
    if (file === '.') return true;
    for (const part of file.split('/')) {
      if (!directories.has(current)) {
        const names = fs
          .statSync(current, { throwIfNoEntry: false })
          ?.isDirectory()
          ? fs.readdirSync(current)
          : [];
        directories.set(current, new Set(names));
      }
      if (!directories.get(current).has(part)) return false;
      current = path.join(current, part);
    }
    return true;
  }
  for (const file of files) {
    if (!exists(file)) continue; // tracked file deleted in the working tree
    for (const { url, line } of document(file).links) {
      if (/^(?:[a-z][a-z0-9+.-]*:|\/\/)/i.test(url)) continue;
      const [, encoded, fragment] = /^([^#]*)(?:#(.*))?$/.exec(url);
      let destination;
      let anchor;
      try {
        destination = decodeURIComponent(encoded.split('?')[0]);
        anchor = fragment && decodeURIComponent(fragment);
      } catch {
        findings.push({ file, line, url, issue: 'invalid URL encoding' });
        continue;
      }
      const referent = !destination
        ? file
        : destination.startsWith('/')
        ? path.posix.normalize(destination.slice(1))
        : path.posix.join(path.posix.dirname(file), destination);
      if (
        referent === '..' ||
        referent.startsWith('../') ||
        /[\\\0]/.test(referent) ||
        !exists(referent.replace(/\/$/, ''))
      ) {
        findings.push({ file, line, url, issue: 'missing local path' });
      } else if (
        anchor &&
        !/^L\d+(?:-L\d+)?$/.test(anchor) &&
        isMarkdown(referent) &&
        !document(referent).anchors.has(anchor)
      ) {
        findings.push({ file, line, url, issue: 'missing Markdown anchor' });
      }
    }
  }
  return findings;
}

if (require.main === module) {
  try {
    const findings = auditLinks(path.resolve(__dirname, '..'));
    for (const { file, line, url, issue } of findings) {
      console.error(`${file}:${line}: ${issue} ${url}`);
    }
    if (findings.length) {
      console.error(`${findings.length} local Markdown link findings.`);
      process.exitCode = 1;
    } else {
      console.log('Local Markdown links are valid.');
    }
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}

module.exports = { auditLinks, sourceFiles };
