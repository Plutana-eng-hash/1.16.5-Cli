import { readFile, writeFile } from 'node:fs/promises';
import { resolve, join } from 'node:path';

const root = resolve('upstream/ezclient');

async function edit(path, transform) {
  const file = join(root, path);
  const before = await readFile(file, 'utf8');
  const after = transform(before);
  if (after === before) throw new Error(`Expected source pattern was not changed in ${path}`);
  await writeFile(file, after, 'utf8');
}

const pkgPath = join(root, 'launcher/package.json');
const pkg = JSON.parse(await readFile(pkgPath, 'utf8'));
pkg.productName = 'Plutana Client';
pkg.build.productName = 'Plutana Client';
pkg.build.appId = 'com.plutana.client';
await writeFile(pkgPath, JSON.stringify(pkg, null, 2) + '\n');

await edit('launcher/src/main/accounts.ts', (s) => {
  s = s.replace("offlineAllowed: DEV_MODE", "offlineAllowed: true");
  s = s.replace("import { DEV_MODE, getAccountsFile,", "import { getAccountsFile,");
  s = s.replaceAll("if (!DEV_MODE) throw new LocalizedError('error.offlineDevOnly');",
    "// Plutana allows offline profiles; online-mode servers still require an authenticated account.");
  return s;
});

await edit('launcher/src/core/instances.ts', (s) =>
  s.replace(
    "fabric: ['fabric-api', 'sodium', 'lithium', 'ferrite-core', 'modmenu'],",
    "fabric: ['fabric-api', 'sodium', 'lithium', 'ferrite-core', 'modmenu', 'phosphor', 'lazydfu', 'dynamic-fps', 'krypton'],"
  )
);

await edit('mod/src/main/resources/fabric.mod.json', (s) =>
  s.replace('"name": "ezclient"', '"name": "Plutana Client"')
   .replace('"description": "PvP-Client mit HUD, Zoom, Cosmetics und Discord Rich Presence."',
     '"description": "Plutana 1.16.5 client: HUD, zoom, cosmetics, and performance features."')
   .replace('"authors": ["ezclient Team"]', '"authors": ["Plutana"]')
);

await edit('launcher/src/renderer/index.html', (s) =>
  s.replace('<title>ezclient</title>', '<title>Plutana Client</title>')
   .replace('<img src="assets/wordmark.png" alt="ezclient" class="splash-logo" />',
     '<div class="splash-logo plutana-wordmark">PLUTANA</div>')
   .replace('<img src="assets/wordmark-alt.png" alt="ezclient" class="brand-wordmark" />',
     '<span class="brand-wordmark plutana-brand">PLUTANA</span>')
);

await edit('launcher/src/renderer/styles.css', (s) =>
  s + `

/* Plutana client branding */
.plutana-wordmark {
  display: grid;
  place-items: center;
  min-height: 76px;
  color: #f1f5fb;
  font-size: 54px;
  font-weight: 900;
  letter-spacing: 0.16em;
  text-shadow: 0 10px 45px rgba(46, 155, 255, 0.38);
}
.plutana-brand {
  display: flex;
  align-items: center;
  height: 30px;
  color: var(--text);
  font-size: 16px;
  font-weight: 900;
  letter-spacing: 0.14em;
}
`
);

await edit('launcher/src/main/main.ts', (s) =>
  s.replace("app.setAppUserModelId('eu.ezclient.launcher');", "app.setAppUserModelId('com.plutana.client');")
);

console.log('Prepared pinned ezclient source as Plutana Client (1.16.5).');
