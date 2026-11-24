(() => {
    const ready = () => {
        if (!document.body.classList.contains('aintrix-login')) return;
        const saved=localStorage.getItem('aintrix-appearance');
        if (['light','dark'].includes(saved)) document.documentElement.dataset.theme=saved;
        for (const card of document.querySelectorAll('.page-card')) {
            const brand=document.createElement('p');brand.className='login-brand';brand.textContent='AINTRIX OS';
            card.querySelector('.page-card-head')?.prepend(brand);
            card.querySelector('.app-logo')?.setAttribute('alt','AINTRIX');
            const note=document.createElement('p');note.className='login-lab-note';
            note.textContent='Isolated development · synthetic data. Use your assigned lab account. Recovery emails and email sign-in links are not delivered while outbound mail is disabled.';
            card.append(note);
        }
        const subtitle=document.querySelector('.for-login .page-card-subtitle');
        if(subtitle) subtitle.textContent='Sign in to your company workspace.';
        const email=document.querySelector('#login_email');
        if(email) email.placeholder='Email or assigned username';
        for(const icon of document.querySelectorAll('.toggle-password')) {
            icon.setAttribute('role','button');icon.setAttribute('tabindex','0');
            const input=document.querySelector(icon.getAttribute('toggle'));
            const sync=()=>{const visible=input.type==='text';icon.setAttribute('aria-label',visible?'Hide password':'Show password');icon.setAttribute('aria-pressed',String(visible));};
            sync();new MutationObserver(sync).observe(input,{attributes:true,attributeFilter:['type']});
            icon.addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)){event.preventDefault();icon.dispatchEvent(new MouseEvent('click',{bubbles:true}));}});
        }
        const main=document.querySelector('main') || document.body;
        const appearance=document.createElement('button');appearance.type='button';appearance.className='login-appearance';appearance.textContent='Switch appearance';
        appearance.onclick=()=>{const theme=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=theme;localStorage.setItem('aintrix-appearance',theme);};
        main.append(appearance);
    };
    if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',ready);else ready();
})();
