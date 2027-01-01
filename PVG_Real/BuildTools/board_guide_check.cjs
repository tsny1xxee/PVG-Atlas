// Exercise the offline shipping guide in Chrome. No local or external server.
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url')
const {chromium}=require(process.env.PVG_PLAYWRIGHT||'playwright-core')
const root=path.resolve(__dirname,'..'),qa=path.join(root,'Survey','Inside')
const name=process.argv[2]||'WalkBoard'
if(!/^\w+$/.test(name))throw Error('Unexpected report target')
const target=path.resolve(process.argv[3]||path.join(root,'WalkBoard','漫游指南.html'))
const preview=process.argv.includes('--preview')
;(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.PVG_CHROME||path.join(process.env.ProgramFiles,'Google','Chrome','Application','chrome.exe'),args:['--disable-background-networking','--disable-sync','--disable-features=Translate']})
 try{
 const results=[]
 for(const width of [1440,920,390]){
    const errors=[],terms={}
    const p=await browser.newPage({viewport:{width,height:width<600?844:990},reducedMotion:'reduce',locale:'zh-CN'})
    p.on('pageerror',e=>errors.push(String(e)))
    p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push('Not offline')})
    await p.addInitScript(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>window.copied=text}}))
    p.setDefaultTimeout(6000)
    await p.goto(pathToFileURL(target).href)
    const result=await p.evaluate(async preview=>{
       const widths=[],routeChecks=[],night=[]
       for(let j=0;j<tours.length;j++){
          routeTabs[j].click()
          routeChecks.push([$('title').textContent,sceneTabs.filter(b=>!b.hidden).length])
          for(let b of sceneTabs.filter(b=>!b.hidden)){
             b.click()
             if(!preview)await $('hero').decode()
             if($('hero').src!==$('photo').href)throw Error('Incorrect image link')
             widths.push($('hero').naturalWidth)
             if(!$('switchLight').hidden){
                const day=$('hero').src
                $('switchLight').click()
                if(!preview)await $('hero').decode()
                if(day===$('hero').src||$('photo').href!==$('hero').src)throw Error('Night mode link')
                night.push($('hero').naturalWidth)
                $('switchLight').click()
                if(!preview)await $('hero').decode()
                if(day!==$('hero').src||$('photo').href!==day)throw Error('Day mode link')
             }
          }
       }
       const links=[...document.querySelectorAll('a[href]')].map(l=>l.getAttribute('href'))
       let lineErrors=[]
       for(const [code,q] of Object.entries(schedule)){
          current=codeIndex.get(code)
          locate(false)
          if(!Number.isFinite(camera.zoom)||!q.line.every(pt=>{
             const [x,y]=project(...pt)
             return x>=0&&x<=plan.clientWidth&&y>=0&&y<=plan.clientHeight
          }))lineErrors.push(code)
       }
       setScene(0)
       if(!preview)await $('hero').decode()
       return {widths,night,links,lineErrors,overflow:document.body.scrollWidth-innerWidth,counts:[places.length,Object.keys(planes).length,Object.keys(schedule).length],routeChecks}
    },preview)
    assert.equal(result.overflow,0)
    assert.deepEqual(result.counts,[1261,18,143])
    assert.deepEqual(result.routeChecks.map(q=>q[1]),[10,6,11,10,10,9])
    assert.deepEqual(result.lineErrors,[])
    assert.equal(result.night.length,12)
    if(!preview)assert([...result.widths,...result.night].every(w=>w>=1280))
    for(const l of result.links)if(!preview&&!l.startsWith('#'))assert(fs.existsSync(path.resolve(path.dirname(target),l)),l)
    await p.screenshot({path:path.join(qa,name+'Guide'+width+'.png')})
    await p.locator('#jump').click()
    assert.equal(await p.locator('#copy').innerText(),'复制 P1547')
    await p.locator('#chooseSeat').click()
    await p.locator('#seatDialog[open]').waitFor()
    const cabinPanel=await p.evaluate(()=>{
       const el=$('seatDialog'),scroller=$('cabinRows')
       return {fit:el.scrollWidth<=el.clientWidth+1&&scroller.scrollWidth<=scroller.clientWidth+1,
          choice:$('chosenSeat').textContent,rows:scroller.querySelectorAll('.srow').length,
          locked:['5D','8C'].every(k=>scroller.querySelector('[data-code="'+k+'"]').disabled)}
    })
    assert(cabinPanel.fit&&cabinPanel.locked&&cabinPanel.choice.includes('6A')&&cabinPanel.rows===47)
    await p.locator('#cabinRows [data-code="6K"]').click()
    await p.screenshot({path:path.join(qa,name+'Seats'+width+'.png')})
    await p.locator('#showSeat').click()
    assert((await p.locator('#codehelp').innerText()).includes('6K'))
    await p.locator('#chooseSeat').click()
    await p.locator('#cabinRows [data-code="6A"]').click()
    await p.keyboard.press('Escape')
    assert((await p.locator('#chooseSeat').innerText()).includes('6K'))
    result.cabins=await p.evaluate(()=>{
       const visited=new Set()
       let places=0,free=0,obstructed=0,reserved=0,taken=0
       for(const fl of Object.values(schedule)){
          const m=seating.cabins[fl.stand],t=seatPlan(fl)
          const goal=seatPosition(fl,5,0)
          const [u,v]=(fl.entry||fl.line.slice(0,-2)).at(-1)
          if(Math.hypot(u-goal.tail[0][0],v-goal.tail[0][1])>.025)throw Error('Check aisle join')
          if(visited.has(fl.stand))continue
          visited.add(fl.stand)
          let ok=0
          m.rows.forEach((mask,i)=>{
             if(mask.length!==t.rows[i][0].length)throw Error('Seat count')
             Array.from(mask).forEach((state,j)=>{
                places++
                const spot=seatPosition(fl,i,j)
                if(spot){
                   if(!spot.tail.flat().every(Number.isFinite)||!['0','1'].includes(state))throw Error('Seat path')
                   ok++
                }else if(state==='x')taken++
                else if(state==='-')obstructed++
                else if(state==='r')reserved++
                else throw Error('Unknown seat state')
             })
          })
          if(ok!==m.free)throw Error('Access tally')
          free+=ok
       }
       return {models:Object.keys(seating.types).length,stand:visited.size,places,free,obstructed,reserved,taken}
    })
    assert.deepEqual(result.cabins,{models:7,stand:103,places:26361,free:21653,obstructed:2295,reserved:206,taken:2207})
    await p.locator('#copy').click()
    assert.equal(await p.evaluate(()=>window.copied),'P1547')
    for(const k of ['T1S1','T2S2','APMT1','APMT1B','APMS1H','捷运','问讯','G171','H105','BOARD','C919','MU1010','A350','SZX','ＢＡＧ２８']){
       await p.fill('#find',k)
       terms[k]=(await p.locator('#results').innerText()).slice(0,84)
       if(!preview&&k==='MU1010')assert(terms[k].includes('P1547'))
       if(k==='T1S1')assert(await p.locator('#chooseSeat').isHidden())
       if(k==='BOARD')assert.equal(await p.locator('.row').count(),143)
       if(k==='C919')assert.equal(await p.locator('.row').count()>=29,true)
    }
    await p.fill('#find','BOARD')
    await p.selectOption('#terminal','S1')
    await p.selectOption('#facility','登机口')
    assert(await p.locator('.row').count()>25)
    await p.locator('#fit').click()
    await p.locator('#locate').click()
    await p.locator('#plus').click()
    await p.locator('#minus').click()
    await p.locator('#catalogue').evaluate(e=>e.scrollIntoView())
    await p.screenshot({path:path.join(qa,name+'Map'+width+'.png')})
    assert.deepEqual(errors,[])
    results.push({width,result,terms,errors})
    await p.close()
    console.log('Guide OK',width,result.counts,'links',result.links.length)
 }
 fs.writeFileSync(path.join(qa,name+'Browser.json'),JSON.stringify(results,null,2))
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
