// ParaphraseLab production build trigger: 2026-09-25
const NLP_API = "https://paraphraselab-nlp.onrender.com";

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json;charset=UTF-8",
      "cache-control": "no-store"
    }
  });
}

async function proxy(request, path) {
  const target = new URL(path, NLP_API);
  const init = {
    method: request.method,
    headers: new Headers(request.headers)
  };

  if (request.method !== "GET" && request.method !== "HEAD") {
    init.body = await request.arrayBuffer();
  }

  const upstream = await fetch(target.toString(), init);
  const headers = new Headers(upstream.headers);
  headers.set("cache-control", "no-store");

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/api/health") {
      return proxy(request, "/health");
    }

    if (url.pathname === "/api/paraphrase" && request.method === "POST") {
      return proxy(request, "/paraphrase");
    }

    if (url.pathname === "/api/word-finder" && request.method === "POST") {
      return proxy(request, "/word-finder");
    }

    return env.ASSETS.fetch(request);
  }
};
