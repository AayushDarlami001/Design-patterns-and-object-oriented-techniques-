export type RealtimeEvent = {
  type: string;
  payload: unknown;
};

export type RealtimeStatus =
  | "connected"
  | "connecting"
  | "down";

type EventHandler = (
  event: RealtimeEvent,
) => void;

type StatusHandler = (
  status: RealtimeStatus,
) => void;


const eventHandlers = new Set<EventHandler>();
const statusHandlers = new Set<StatusHandler>();

let socket: WebSocket | null = null;
let reconnectTimer: number | null = null;

let currentStatus: RealtimeStatus = "down";

let reconnectDelay = 1000;

const MAX_RECONNECT_DELAY = 5000;


function getWebSocketUrl(): string {
  const apiBase =
    import.meta.env.VITE_API_BASE_URL?.trim() ||
    "http://127.0.0.1:8000";

  const url = new URL(apiBase);

  url.protocol =
    url.protocol === "https:"
      ? "wss:"
      : "ws:";

  url.pathname = "/api/ws";
  url.search = "";
  url.hash = "";

  return url.toString();
}


function setStatus(
  status: RealtimeStatus,
): void {
  currentStatus = status;

  for (const handler of statusHandlers) {
    handler(status);
  }
}


function notifyEvent(
  event: RealtimeEvent,
): void {
  for (const handler of eventHandlers) {
    handler(event);
  }
}


function scheduleReconnect(): void {
  if (
    reconnectTimer !== null ||
    eventHandlers.size === 0
  ) {
    return;
  }

  reconnectTimer = window.setTimeout(
    () => {
      reconnectTimer = null;
      connect();
    },
    reconnectDelay,
  );

  reconnectDelay = Math.min(
    reconnectDelay * 2,
    MAX_RECONNECT_DELAY,
  );
}


function connect(): void {
  if (
    socket !== null &&
    (
      socket.readyState === WebSocket.OPEN ||
      socket.readyState === WebSocket.CONNECTING
    )
  ) {
    return;
  }

  if (eventHandlers.size === 0) {
    return;
  }

  setStatus("connecting");

  const ws = new WebSocket(
    getWebSocketUrl(),
  );

  socket = ws;

  ws.onopen = () => {
    if (socket !== ws) {
      return;
    }

    reconnectDelay = 1000;

    setStatus("connected");
  };

  ws.onmessage = (
    message: MessageEvent<string>,
  ) => {
    try {
      const parsed = JSON.parse(
        message.data,
      ) as RealtimeEvent;

      if (
        typeof parsed !== "object" ||
        parsed === null ||
        typeof parsed.type !== "string"
      ) {
        return;
      }

      notifyEvent(parsed);
    } catch {
      console.warn(
        "Ignoring invalid realtime message",
      );
    }
  };

  ws.onerror = () => {
    if (socket !== ws) {
      return;
    }

    setStatus("down");
  };

  ws.onclose = () => {
    if (socket !== ws) {
      return;
    }

    socket = null;

    setStatus("down");

    scheduleReconnect();
  };
}


function disconnectIfUnused(): void {
  if (eventHandlers.size > 0) {
    return;
  }

  if (reconnectTimer !== null) {
    window.clearTimeout(
      reconnectTimer,
    );

    reconnectTimer = null;
  }

  if (socket !== null) {
    const currentSocket = socket;

    socket = null;

    currentSocket.close();
  }

  setStatus("down");
}


export function subscribeRealtime(
  onEvent: (
    event: RealtimeEvent,
  ) => void,
): () => void {
  eventHandlers.add(onEvent);

  connect();

  return () => {
    eventHandlers.delete(onEvent);

    disconnectIfUnused();
  };
}


export function subscribeRealtimeStatus(
  onStatus: (
    status: RealtimeStatus,
  ) => void,
): () => void {
  statusHandlers.add(onStatus);

  onStatus(currentStatus);

  return () => {
    statusHandlers.delete(onStatus);
  };
}


export function getRealtimeStatus():
  RealtimeStatus {
  return currentStatus;
}