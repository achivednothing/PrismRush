import {postId} from './source.mjs';

// Only the source tab number and public post ID cross tabs. No signed links in history.
chrome.action.onClicked.addListener(tab => {
  const id = postId(tab.url);
  const target = new URL(chrome.runtime.getURL('editor.html'));
  if (id) target.hash = `${tab.id}/${id}`;
  chrome.tabs.create({url:target.href});
});
