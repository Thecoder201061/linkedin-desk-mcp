<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>LinkedIn Desk · Review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#e7efe9;color:#142f29;font:16px/1.5 Arial,sans-serif;padding:5vh 5%}
main{max-width:660px;margin:auto}header,footer,section{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{font-size:18px;letter-spacing:-.6px}b i{background:#164c39;color:#ddff96;padding:6px 9px;border-radius:8px;margin-right:9px;font: bold 17px Georgia}
small{font:12px monospace;letter-spacing:1px;text-transform:uppercase}article{background:#fffffc;border:1px solid #cfdbd3;border-radius:22px;padding:clamp(18px,4vw,35px);margin-top:24px;box-shadow:0 9px 30px #243d3210}
h1{font:normal 36px Georgia;letter-spacing:-1.5px;margin:0}strong{font-size:13px;background:#e5f5cc;padding:5px 12px;border-radius:50px}
textarea{display:block;width:100%;height:245px;border:0;border-block:1px solid #dde4df;background:transparent;font:17px/1.48 Arial;color:inherit;padding:18px 0;margin:18px 0;resize:vertical}
button,a{border:1px solid #c8d8cf;cursor:pointer;padding:11px 18px;border-radius:30px;font:bold 14px Arial;color:inherit;text-decoration:none}
button{background:#154d3a;color:white}button:hover{background:#237457}p{font-size:14px;color:#496258;text-align:center}span{font:13px monospace}
</style>
<main><header><b><i>D</i>LinkedIn Desk</b><small>Local preview &nbsp; / &nbsp; v@REV@</small></header>
<article><section><h1>Review your @KIND@</h1><strong>Draft</strong></section>
<textarea readonly aria-label="Draft">
@BODY@</textarea>
<footer><span></span><section><button type="button">Copy text</button><a target="_blank" rel="noreferrer noopener" href="@TARGET@">Open LinkedIn</a></section></footer></article>
<p role="status">Check the latest version and your audience before posting.</p></main>
<script>
const box=document.querySelector('textarea'), msg=document.querySelector('p'), button=document.querySelector('button');

document.querySelector('span').textContent=Array.from(box.value).length+' characters';
button.onclick=async()=>{
 try{await navigator.clipboard.writeText(box.value);button.textContent='Copied';msg.textContent='Copied to clipboard. Paste and publish on LinkedIn when ready.'}
 catch{box.select();msg.textContent='Text selected. Use your device’s Copy command.'}
}
</script></html>
