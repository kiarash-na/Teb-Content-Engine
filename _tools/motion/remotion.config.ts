import { Config } from "@remotion/cli/config";
// 8 GB RAM in WSL: keep concurrency low and the offthread video cache bounded.
Config.setConcurrency(3);
Config.setOffthreadVideoCacheSizeInBytes(1024 * 1024 * 1024);
Config.setVideoImageFormat("jpeg");
Config.setJpegQuality(92);
Config.setChromiumOpenGlRenderer("angle");
