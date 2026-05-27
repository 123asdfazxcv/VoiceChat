// NeteaseCloudMusicApi server launcher for Voice Chat
async function start() {
    const { server } = require('NeteaseCloudMusicApi');
    const port = parseInt(process.argv[2]) || 3000;

    try {
        await server.serveNcmApi({ port, checkVersion: false });
        // Server is now listening
        process.stdout.write(`NETEASE_API_READY:${port}\n`);
    } catch (e) {
        process.stderr.write(`SERVER_ERROR:${e.message}\n`);
        process.exit(1);
    }
}

start();

// Keep alive
process.on('SIGTERM', () => process.exit(0));
