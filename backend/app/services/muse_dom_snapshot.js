({prompt, messageSelector}) => {
    const root = document.querySelector('[role="log"][aria-label="Chat messages"]') || document.querySelector('[role="log"]');
    if (!root) return {available:false, messages:[], streaming:false};
    const norm = text => text.replace(/\s+/g,' ').trim();
    const nodes = messageSelector ? [...root.querySelectorAll(messageSelector)] : [...root.children];
    const messages = [];
    for (const node of nodes) {
        const author = node.getAttribute('data-message-author-role') || node.getAttribute('data-author-role') || node.getAttribute('data-role');
        if (author === 'user' || node.getAttribute('data-is-user') === 'true') continue;
        const content = (node.innerText || '').trim();
        if (norm(content) === norm(prompt)) continue;
        const videos = [...node.querySelectorAll('video')].map((video,index) => {
            const key = `${messages.length}-${index}`;
            video.setAttribute('data-muse-video-key',key);
            return {key,src:video.currentSrc || video.src || video.querySelector('source')?.src || ''};
        });
        // Ignore empty layout wrappers, but include video-only responses.
        if (!content && !videos.length) continue;
        node.setAttribute('data-muse-message-index',String(messages.length));
        messages.push({id:node.getAttribute('data-message-id') || node.id || null,text:content,videos});
    }
    return {available:true,messages, streaming:!!root.querySelector('[aria-busy="true"],[data-streaming="true"]')};
}