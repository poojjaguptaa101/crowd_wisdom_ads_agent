const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');

// Determine which script to render (0, 1, or 2)
const scriptIndex = parseInt(process.argv[2] || '0', 10);
const outputName = process.argv[3] || `ad_script_${scriptIndex}.mp4`;

const projectRoot = path.resolve(__dirname, '..');
const dataDir = path.join(projectRoot, 'data');
const templatesDir = path.join(projectRoot, 'templates');
const outputDir = path.join(projectRoot, 'output');
const scriptsFile = path.join(dataDir, 'ad_scripts.json');

// Get static ffmpeg binary path
const ffmpeg = require('ffmpeg-static');

async function main() {
    console.log(`Starting video render for Script Index: ${scriptIndex}`);

    if (!fs.existsSync(scriptsFile)) {
        console.error(`Scripts file not found at: ${scriptsFile}. Run the Script Agent first.`);
        process.exit(1);
    }

    const scripts = JSON.parse(fs.readFileSync(scriptsFile, 'utf8'));
    if (scriptIndex < 0 || scriptIndex >= scripts.length) {
        console.error(`Invalid script index. Must be between 0 and ${scripts.length - 1}`);
        process.exit(1);
    }

    const script = scripts[scriptIndex];
    const scriptTypeLog = script.script_type || script.type || 'Pain-based';
    console.log(`Rendering Script Type: ${scriptTypeLog} - "${script.title}"`);

    // Launch puppeteer
    const launchOptions = {
        headless: 'new',
        args: ['--no-sandbox', '--disable-setuid-sandbox']
    };
    if (process.env.PUPPETEER_EXECUTABLE_PATH) {
        launchOptions.executablePath = process.env.PUPPETEER_EXECUTABLE_PATH;
    }
    const browser = await puppeteer.launch(launchOptions);
    const page = await browser.newPage();
    await page.setViewport({ width: 1080, height: 1920 });

    const tempFiles = [];
    const concatLines = [];

    // Map script type to html template type parameter
    const scriptType = script.script_type || script.type || 'Pain-based';
    let visualType = 'pain';
    if (scriptType.includes('Data')) visualType = 'data';
    else if (scriptType.includes('Value') || scriptType.includes('help') || scriptType.includes('Transformation')) visualType = 'value';

    const baseHtmlUrl = 'file:///' + path.join(templatesDir, 'base.html').replace(/\\/g, '/');

    for (let i = 0; i < script.scenes.length; i++) {
        const scene = script.scenes[i];
        console.log(`Rendering scene ${scene.scene_num}/${script.scenes.length} (${scene.duration}s)...`);

        // Construct URL query parameters
        const urlParams = new URLSearchParams();
        urlParams.append('title', scene.visual.substring(0, 40) + '...'); // Short title from visual
        urlParams.append('caption', scene.voiceover);
        urlParams.append('type', visualType);
        urlParams.append('badge', scriptType.toUpperCase());
        
        // Add dynamic titles for visual cues
        if (i === 0) urlParams.set('title', script.hook.substring(0, 35) + '...');
        else if (i === script.scenes.length - 1) urlParams.set('title', 'Get Started Now');
        else urlParams.set('title', script.title);

        const targetUrl = `${baseHtmlUrl}?${urlParams.toString()}`;
        
        await page.goto(targetUrl, { waitUntil: 'networkidle0' });
        
        // Wait for animation
        await new Promise(r => setTimeout(r, 1000));

        const tempImgPath = path.join(dataDir, `temp_scene_${i}.png`);
        await page.screenshot({ path: tempImgPath });
        
        tempFiles.push(tempImgPath);
        
        // Format concat lines for ffmpeg (escape single quotes and handle slashes)
        const escapedPath = tempImgPath.replace(/\\/g, '/');
        concatLines.push(`file '${escapedPath}'`);
        concatLines.push(`duration ${scene.duration}`);
    }

    // FFmpeg concat demuxer requires repeating the last file without duration
    const lastEscapedPath = tempFiles[tempFiles.length - 1].replace(/\\/g, '/');
    concatLines.push(`file '${lastEscapedPath}'`);

    await browser.close();

    // Write concat.txt
    const concatFile = path.join(dataDir, 'concat.txt');
    fs.writeFileSync(concatFile, concatLines.join('\n'));
    console.log('Concat text file written.');

    // Run FFmpeg to compile the MP4 video
    const finalVideoPath = path.join(outputDir, outputName);
    const ffmpegCommand = `"${ffmpeg}" -y -f concat -safe 0 -i "${concatFile}" -pix_fmt yuv420p -r 30 "${finalVideoPath}"`;
    
    console.log('Compiling video using FFmpeg...');
    exec(ffmpegCommand, (error, stdout, stderr) => {
        // Clean up temp files
        tempFiles.forEach(file => {
            if (fs.existsSync(file)) fs.unlinkSync(file);
        });
        if (fs.existsSync(concatFile)) fs.unlinkSync(concatFile);

        if (error) {
            console.error(`FFmpeg compile failed: ${error.message}`);
            process.exit(1);
        }
        
        console.log(`SUCCESS: Video successfully rendered to: ${finalVideoPath}`);
    });
}

main().catch(err => {
    console.error(`Render script execution error: ${err}`);
    process.exit(1);
});
