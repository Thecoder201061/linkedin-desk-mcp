<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>LinkedIn Desk · Review</title>
<style>
body{margin:8vh auto;padding:0 5%;max-width:680px;background:#f3f5f2;color:#102d31;font:16px/1.55 system-ui}
header{display:flex;justify-content:space-between;letter-spacing:.1em;font-size:13px}
h1{font:normal 42px Georgia}textarea{display:block;box-sizing:border-box;width:100%;height:40vh;background:white;border:1px solid #bccbc8;border-radius:16px;font:inherit;color:inherit;padding:22px}
button,a{display:inline-block;background:#005e56;color:white;border:none;border-radius:22px;padding:11px 20px;text-decoration:none;font:inherit;cursor:pointer;margin:12px 4px 0 0}
a{background:#d8e8e3;color:inherit}small{display:block;margin:12px 0}
</style>
<header><strong>LINKEDIN DESK</strong><span>LOCAL COPY / R@REV@</span></header>
<h1>Review your @KIND@</h1>
<textarea readonly aria-label="Draft">@BODY@</textarea>
<small>Snapshot only. Check the latest revision and audience before sharing.</small>
<button type="button">Copy text</button>
<a target="_blank" rel="noreferrer noopener" href="@TARGET@">Open LinkedIn ↗</a>
<p role="status">Paste the text and submit it yourself on LinkedIn.</p>
<script>
document.querySelector('button').onclick=async()=>{
 const box=document.querySelector('textarea'), status=document.querySelector('p');
 try{await navigator.clipboard.writeText(box.value);status.textContent='Copied. Nothing has been posted.'}
 catch{box.select();status.textContent='Text selected. Use your device’s Copy command.'}
}
</script></html>
