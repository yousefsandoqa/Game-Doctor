import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Check,
  ChevronDown,
  Cpu,
  Download,
  Github,
  HeartPulse,
  Menu,
  MonitorDown,
  Network,
  ShieldCheck,
  Wifi,
  X,
} from 'lucide-react';
import './styles.css';
import './typography.css';

const DOWNLOAD_REPOSITORY = import.meta.env.VITE_DOWNLOAD_REPOSITORY || '';
const MICROSOFT_STORE_URL = import.meta.env.VITE_MICROSOFT_STORE_URL
  || 'https://apps.microsoft.com/store/detail/9PNXQ4V639FC?cid=DevShareMCLPCS';
const MICROSOFT_STORE_LINK_READY = !MICROSOFT_STORE_URL.includes('REPLACE_WITH_STORE_PRODUCT_ID');
const RELEASES_URL = DOWNLOAD_REPOSITORY
  ? `https://github.com/${DOWNLOAD_REPOSITORY}/releases/latest`
  : '';
const RELEASE_API_URL = DOWNLOAD_REPOSITORY
  ? `https://api.github.com/repos/${DOWNLOAD_REPOSITORY}/releases/latest`
  : '';
const latestReleaseAssetUrl = (filename) =>
  `${RELEASES_URL}/download/${encodeURIComponent(filename)}`;
const RELEASE_ASSET_NAMES = {
  macApple: 'GameDoctor-macOS-AppleSilicon.pkg',
  macIntel: 'GameDoctor-macOS-Intel.pkg',
};

function AppleMark({ className = '' }) {
  return <span className={`apple-mark ${className}`} aria-hidden="true"></span>;
}

function MicrosoftMark() {
  return (
    <svg className="microsoft-mark" viewBox="0 0 20 20" aria-hidden="true">
      <path fill="#f25022" d="M1 1h8.5v8.5H1z" />
      <path fill="#7fba00" d="M10.5 1H19v8.5h-8.5z" />
      <path fill="#00a4ef" d="M1 10.5h8.5V19H1z" />
      <path fill="#ffb900" d="M10.5 10.5H19V19h-8.5z" />
    </svg>
  );
}

function detectPlatform() {
  const platform = `${navigator.userAgentData?.platform || ''} ${navigator.platform || ''} ${navigator.userAgent}`.toLowerCase();
  if (platform.includes('win')) return 'windows';
  if (platform.includes('mac') || platform.includes('darwin')) return 'mac';
  return 'other';
}

function SignalGraph() {
  return (
    <svg className="signal-graph" viewBox="0 0 640 220" role="img" aria-label="Illustration of stable ping and a lag spike">
      <defs>
        <linearGradient id="area" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#b9f45d" stopOpacity=".23" />
          <stop offset="100%" stopColor="#b9f45d" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="spike" x1="0" x2="1">
          <stop offset="0%" stopColor="#b9f45d" />
          <stop offset="100%" stopColor="#ff835b" />
        </linearGradient>
      </defs>
      {[40, 84, 128, 172].map((y) => <line key={y} x1="42" x2="620" y1={y} y2={y} className="graph-grid" />)}
      {[42, 187, 332, 477, 620].map((x) => <line key={x} x1={x} x2={x} y1="25" y2="184" className="graph-grid graph-grid-vertical" />)}
      <path d="M42 130 C90 126 116 135 155 128 S220 120 252 126 S310 139 348 128 S402 122 432 128 L456 123 L478 42 L499 151 L521 124 C555 129 586 119 620 125 L620 184 L42 184 Z" fill="url(#area)" />
      <path d="M42 130 C90 126 116 135 155 128 S220 120 252 126 S310 139 348 128 S402 122 432 128 L456 123" className="graph-line" />
      <path d="M456 123 L478 42 L499 151 L521 124" className="graph-line graph-spike" />
      <path d="M521 124 C555 129 586 119 620 125" className="graph-line" />
      <circle cx="478" cy="42" r="5" className="spike-dot" />
      <rect x="445" y="22" width="84" height="27" rx="8" className="spike-tag" />
      <text x="457" y="40" className="spike-label">SPIKE 184 ms</text>
      <text x="42" y="207" className="graph-label">00:00</text>
      <text x="322" y="207" textAnchor="middle" className="graph-label">SESSION TIMELINE</text>
      <text x="620" y="207" textAnchor="end" className="graph-label">NOW</text>
    </svg>
  );
}

function OverlayPreview() {
  return (
    <div className="overlay-stage" aria-label="Game Doctor overlay preview">
      <div className="stage-glow" />
      <div className="stage-crosshair stage-crosshair-one" />
      <div className="stage-crosshair stage-crosshair-two" />
      <div className="game-silhouette">
        <div className="mountain mountain-back" />
        <div className="mountain mountain-front" />
        <div className="terrain-grid" />
        <span className="stage-coord coord-one">N 42° 21.7′</span>
        <span className="stage-coord coord-two">E 71° 03.4′</span>
      </div>
      <div className="overlay-card">
        <div className="overlay-head">
          <div className="mini-mark"><Activity size={13} strokeWidth={2.7} /></div>
          <span>GAME DOCTOR <i>LIVE</i></span>
          <span className="overlay-dots"><b /><b /><b /></span>
        </div>
        <div className="overlay-stats">
          <div><small>LATENCY</small><strong>24<span>ms</span></strong><em className="good"><ArrowDownRight size={12} /> 2ms</em></div>
          <div><small>PACKET LOSS</small><strong>0.0<span>%</span></strong><em>STABLE</em></div>
          <div><small>CPU LOAD</small><strong>38<span>%</span></strong><em>16 CORES</em></div>
        </div>
        <div className="overlay-chart-label"><span>NETWORK · LAST 60 SEC</span><span>1.1.1.1</span></div>
        <div className="overlay-chart">
          <svg viewBox="0 0 340 66" preserveAspectRatio="none" aria-hidden="true">
            {[16, 33, 50].map((y) => <line key={y} x1="0" x2="340" y1={y} y2={y} />)}
            <path d="M0 39 L18 37 L35 40 L52 35 L69 37 L86 34 L103 38 L120 36 L137 39 L154 35 L171 37 L188 34 L205 38 L222 36 L239 40 L256 35 L273 38 L290 34 L307 37 L324 32 L340 35" />
          </svg>
        </div>
        <div className="overlay-foot"><span><i className="live-dot" /> CONNECTION HEALTHY</span><span>SESSION 00:14:32</span></div>
      </div>
      <div className="stage-chip chip-top"><Wifi size={13} /> NETWORK NORMAL</div>
      <div className="stage-chip chip-bottom"><span className="chip-key">SESSION</span> PERFORMANCE HUD</div>
    </div>
  );
}

function App() {
  const [platform, setPlatform] = useState(detectPlatform);
  const [macArchitecture, setMacArchitecture] = useState('macApple');
  const [menuOpen, setMenuOpen] = useState(false);
  const [releaseAssets, setReleaseAssets] = useState(null);
  useEffect(() => {
    if (!RELEASE_API_URL) {
      setReleaseAssets({ assets: {}, version: null });
      return undefined;
    }
    let active = true;
    fetch(RELEASE_API_URL, { headers: { Accept: 'application/vnd.github+json' } })
      .then((response) => response.ok ? response.json() : null)
      .then((release) => {
        const assets = Object.fromEntries((release?.assets || []).map((item) => [
          item.name,
          { url: item.browser_download_url },
        ]));
        if (active) setReleaseAssets({ assets, version: release?.tag_name || null });
      })
      .catch(() => {
        if (active) setReleaseAssets({ assets: {}, version: null });
      });
    return () => { active = false; };
  }, []);
  const platforms = [
    { id: 'windows', name: 'Windows', detail: 'Windows 10 / 11 · x64', icon: 'windows' },
    { id: 'mac', name: 'macOS', detail: 'Choose your Mac architecture', icon: 'apple' },
  ];
  const macDownload = {
    macApple: { asset: RELEASE_ASSET_NAMES.macApple, label: 'Download for Apple silicon', note: 'M-series Macs · .pkg installer' },
    macIntel: { asset: RELEASE_ASSET_NAMES.macIntel, label: 'Download for Intel Mac', note: 'Intel-based Macs · .pkg installer' },
  }[macArchitecture];
  const asset = platform === 'mac' ? releaseAssets?.assets?.[macDownload.asset] : null;
  const installerReady = Boolean(asset?.url);
  const selectedDownload = platform === 'mac' && installerReady
    ? { ...macDownload, href: latestReleaseAssetUrl(macDownload.asset) }
    : null;

  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="site-shell">
      <div className="announcement"><span className="announcement-mark"><span /> IN EARLY ACCESS</span><span>Less guessing. More game.</span><a href="#download">Meet Game Doctor <ArrowRight size={13} /></a></div>
      <header className="site-header">
        <a className="brand" href="#home" aria-label="Game Doctor home">
          <span className="brand-symbol"><Activity size={19} strokeWidth={2.8} /></span>
          <span>GAME<span className="brand-light">DOCTOR</span><small>PERFORMANCE TOOLS</small></span>
        </a>
        <button className="mobile-menu-toggle" onClick={() => setMenuOpen(!menuOpen)} aria-label="Toggle navigation">{menuOpen ? <X /> : <Menu />}</button>
        <nav className={menuOpen ? 'main-nav nav-open' : 'main-nav'} aria-label="Main navigation">
          <a href="#product" onClick={closeMenu}>Product</a>
          <a href="#about" onClick={closeMenu}>About</a>
          <a href="#ownership" onClick={closeMenu}>Ownership</a>
          <a className="nav-download" href="#download" onClick={closeMenu}>Get the app <ArrowUpRight size={15} /></a>
        </nav>
      </header>

      <main>
        <section className="hero section-wrap" id="home">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-line" /> BUILT FOR THE MOMENT IT MATTERS</div>
            <h1>Know what’s<br />holding you <span>back.</span></h1>
            <p className="hero-intro">A clear read on your connection and your PC—so when the game stutters, you know where to look.</p>
            <div className="hero-actions">
              {platform === 'windows' ? (
                <a className="button button-primary" href={MICROSOFT_STORE_URL} target="_blank" rel="noreferrer"><MicrosoftMark /> Get it from Microsoft Store <ArrowRight size={16} /></a>
              ) : selectedDownload ? (
                <a className="button button-primary" href={selectedDownload.href}><Download size={17} /> {selectedDownload.label} <ArrowRight size={16} /></a>
              ) : (
                <a className="button button-primary" href="#download"><MonitorDown size={17} /> Find your download <ArrowRight size={16} /></a>
              )}
              <a className="button button-quiet" href="#product">Explore the overlay <ArrowDownRight size={15} /></a>
            </div>
            <div className="platform-note"><ShieldCheck size={14} /> {platform === 'windows' ? 'Windows 10 / 11 · 64-bit' : selectedDownload ? selectedDownload.note : 'Available for Windows and macOS'} <span className="note-divider" /> Free during early access</div>
          </div>
          <div className="hero-visual"><OverlayPreview /><div className="visual-caption"><span>01 / DESKTOP PERFORMANCE HUD CONCEPT</span><span>DESIGNED TO STAY OUT OF YOUR WAY</span></div></div>
          <div className="hero-bottomline"><span>NETWORK CLARITY. SYSTEM INSIGHT.</span><span>SCROLL TO EXPLORE <ChevronDown size={14} /></span></div>
        </section>

        <section className="product-section section-wrap" id="product">
          <div className="section-kicker">01 — THE PRODUCT</div>
          <div className="product-heading"><h2>Your next match,<br /><span>with the full picture.</span></h2><p>Game Doctor brings the signals that matter into one lightweight desktop companion. See the spike. See what else was happening. Get back to playing.</p></div>
          <div className="product-grid">
            <article className="feature-card feature-network">
              <div className="feature-top"><span className="feature-index">01</span><span className="feature-icon"><Network size={18} /></span></div>
              <h3>Connection, decoded.</h3><p>Track latency to your router, the wider internet, and your game server. Spot where the slowdown begins.</p>
              <div className="mini-metrics"><div><small>ROUTER</small><strong>4 <i>ms</i></strong></div><div><small>INTERNET</small><strong>24 <i>ms</i></strong></div><div><small>LOSS</small><strong>0.0 <i>%</i></strong></div></div>
            </article>
            <article className="feature-card feature-system">
              <div className="feature-top"><span className="feature-index">02</span><span className="feature-icon"><Cpu size={18} /></span></div>
              <h3>Your system, in view.</h3><p>Keep an eye on CPU, memory, disk, and supported GPU activity without leaving the session.</p>
              <div className="resource-list"><div><span>CPU</span><div><i style={{ width: '38%' }} /></div><b>38%</b></div><div><span>MEMORY</span><div><i style={{ width: '62%' }} /></div><b>62%</b></div><div><span>DISK</span><div><i style={{ width: '47%' }} /></div><b>47%</b></div></div>
            </article>
            <article className="feature-card feature-evidence">
              <div className="feature-top"><span className="feature-index">03</span><span className="feature-icon"><HeartPulse size={18} /></span></div>
              <h3>Evidence, not guesses.</h3><p>Review a five-minute lag timeline, get practical PC health advice, and export a timestamped report.</p>
              <div className="evidence-preview"><span className="evidence-dot" /><span>12:42:08</span><span>INTERNET SPIKE</span><b>184 ms</b></div>
              <div className="evidence-preview"><span className="evidence-dot muted-dot" /><span>12:42:09</span><span>ROUTER</span><b>4 ms</b></div>
            </article>
          </div>
          <div className="graph-showcase"><div className="graph-copy"><span className="section-kicker">A SESSION, MADE VISIBLE</span><h3>Not just a number.<br />A moment in context.</h3><p>Follow your network through a rolling five-minute timeline. Spikes are marked, lines stay readable, and the same timestamps carry into your evidence export.</p><a href="#download" className="text-link">Get a clearer picture <ArrowRight size={15} /></a></div><div className="graph-frame"><div className="graph-frame-head"><span><i className="live-dot" /> LIVE SESSION</span><span>NETWORK LATENCY <b>MS</b></span></div><SignalGraph /><div className="graph-legend"><span><i className="legend-router" /> ROUTER</span><span><i className="legend-internet" /> INTERNET</span><span><i className="legend-game" /> GAME SERVER</span><span><i className="legend-spike" /> SPIKE DETECTED</span></div></div></div>
        </section>

        <section className="about-section" id="about">
          <div className="section-wrap about-inner">
            <div className="section-kicker">02 — ABOUT GAME DOCTOR</div>
            <div className="about-content"><div><h2>Built for players<br />who want <span>answers.</span></h2></div><div className="about-body"><p>Game Doctor is an independent performance-tools project focused on making PC and network diagnostics easier to understand. It brings the essentials together in a thoughtful, game-inspired interface—without burying you in charts you can’t use.</p><p>Start a session, play as usual, and use the timeline and timestamped evidence to narrow down what happened. Your measurements stay on your computer unless you choose to export them.</p><div className="about-values"><span><Check size={14} /> Local-first by design</span><span><Check size={14} /> Clear, practical guidance</span><span><Check size={14} /> Made for real sessions</span></div></div></div>
          </div>
        </section>

        <section className="ownership-section section-wrap" id="ownership">
          <div className="section-kicker">03 — CODE OWNERSHIP</div>
          <div className="ownership-card"><div className="owner-mark"><Github size={23} /></div><div className="owner-info"><span className="owner-label">PROJECT OWNER &amp; MAINTAINER</span><h2>@yousefsandoqa</h2><p>Product direction, code review, and project maintenance.</p></div><a href="https://github.com/yousefsandoqa" className="owner-link" target="_blank" rel="noreferrer">Owner profile <ArrowUpRight size={15} /></a></div>
          <p className="ownership-note">Project code ownership is managed in the private source repository. Product feedback can be sent through the owner profile.</p>
        </section>

        <section className="download-section" id="download">
          <div className="section-wrap download-inner">
            <div className="download-copy"><div className="section-kicker"><span className="eyebrow-line" /> 04 — GET GAME DOCTOR</div><h2>Make your next<br />session <span>make sense.</span></h2><p>Choose your system to get the right installer. Set up once, then launch Game Doctor before you play.</p><div className="download-assurance"><span><Check size={14} /> Free during early access</span><span><ShieldCheck size={14} /> Secure installer download</span></div></div>
            <div className="download-panel">
              <div className="download-panel-head"><span>SELECT YOUR PLATFORM</span><span className="platform-detected"><i /> {platform === 'mac' ? 'CHOOSE MAC TYPE' : platform === 'other' ? 'CHOOSE BELOW' : 'PLATFORM DETECTED'}</span></div>
              <div className="platform-options">
                {platforms.map((option) => (
                  <button
                    key={option.id}
                    type="button"
                    className={`platform-option ${platform === option.id ? 'platform-selected' : ''}`}
                    onClick={() => setPlatform(option.id)}
                  >
                    <span className="platform-glyph">
                      {option.icon === 'apple' ? <AppleMark /> : <span className="windows-glyph" aria-hidden="true">⊞</span>}
                    </span>
                    <span className="platform-label"><b>{option.name}</b><small>{option.detail}</small></span>
                    {platform === option.id && <Check size={17} className="platform-check" />}
                  </button>
                ))}
              </div>
              {platform === 'mac' && (
                <div className="architecture-options" aria-label="Choose your Mac architecture">
                  <span className="architecture-title">Choose your Mac type</span>
                  <div className="architecture-grid">
                    <button type="button" className={`architecture-option ${macArchitecture === 'macApple' ? 'architecture-selected' : ''}`} onClick={() => setMacArchitecture('macApple')}>
                      <span><b>Apple silicon</b><small>M1 · M2 · M3 · M4</small></span>
                      {macArchitecture === 'macApple' && <Check size={15} />}
                    </button>
                    <button type="button" className={`architecture-option ${macArchitecture === 'macIntel' ? 'architecture-selected' : ''}`} onClick={() => setMacArchitecture('macIntel')}>
                      <span><b>Intel</b><small>Intel-based Macs</small></span>
                      {macArchitecture === 'macIntel' && <Check size={15} />}
                    </button>
                  </div>
                </div>
              )}
              <div className="download-panel-action">
                {platform === 'mac' && <>
                  <a className={`button ${installerReady ? 'button-primary' : 'button-disabled'} download-button`} href={installerReady ? latestReleaseAssetUrl(macDownload.asset) : '#download'} aria-disabled={!installerReady}><Download size={17} /> {installerReady ? macDownload.label : `${macDownload.label.replace('Download for ', '')} installer not published yet`} <ArrowRight size={16} /></a>
                  <span className="download-sub">{macArchitecture === 'macIntel' ? 'Intel Mac selected' : 'Apple silicon selected'} · Matching installer ready below</span>
                </>}
                {platform === 'windows' && <div className="store-cta">
                  {MICROSOFT_STORE_LINK_READY ? (
                    <a className="button store-button" href={MICROSOFT_STORE_URL} target="_blank" rel="noreferrer">
                      <MicrosoftMark />
                      Get it from Microsoft Store
                      <ArrowUpRight size={15} />
                    </a>
                  ) : (
                    <button className="button store-button store-button-pending" type="button" disabled>
                      <MicrosoftMark />
                      Get it from Microsoft Store
                      <span className="store-coming-soon">Coming soon</span>
                    </button>
                  )}
                  {!MICROSOFT_STORE_LINK_READY && <span className="store-note">Store listing link will be active once the app is published.</span>}
                </div>}
                {platform === 'other' && <span className="download-sub">Select Windows or macOS above to continue.</span>}
                {releaseAssets && !installerReady && platform.startsWith('mac') && <span className="download-sub">The installer is not published yet. Please check back soon.</span>}
                {releaseAssets?.version && <span className="download-sub">Latest version: {releaseAssets.version}</span>}
                {RELEASES_URL && <a href={RELEASES_URL} className="all-releases" target="_blank" rel="noreferrer">View releases and checksums <ArrowUpRight size={14} /></a>}
              </div>
              <div className="install-note"><ShieldCheck size={15} /><span><b>Installer, then you’re in.</b> Windows setup adds a desktop shortcut. On Mac, open the .pkg installer and follow the steps to add Game Doctor to Applications.</span></div>
            </div>
          </div>
        </section>
      </main>

      <footer className="site-footer section-wrap"><a className="brand footer-brand" href="#home"><span className="brand-symbol"><Activity size={18} strokeWidth={2.8} /></span><span>GAME<span className="brand-light">DOCTOR</span><small>PERFORMANCE TOOLS</small></span></a><span className="footer-copy">© {new Date().getFullYear()} Game Doctor · Independent project</span><div className="footer-links"><a href="#about">About</a><a href="#ownership">Ownership</a><a href={`${import.meta.env.BASE_URL}privacy-policy.html`}>Privacy</a>{RELEASES_URL && <a href={RELEASES_URL} target="_blank" rel="noreferrer">Downloads <ArrowUpRight size={12} /></a>}</div></footer>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
