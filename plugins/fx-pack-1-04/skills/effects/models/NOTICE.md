# Models

- `yunet.onnx`: YuNet face detector (face_detection_yunet_2023mar) from https://github.com/opencv/opencv_zoo, MIT licence.
- `selfie_segmenter.tflite`: MediaPipe Selfie Segmenter from https://ai.google.dev/edge/mediapipe/solutions/vision/image_segmenter, Apache License 2.0.
- `rvm_mobilenetv3_fp32.onnx` (not in this repo, downloaded by `scripts/setup.sh`): Robust Video Matting by Shanchuan Lin et al., https://github.com/PeterL1n/RobustVideoMatting, GNU General Public License v3.0. Used for cleaner person cut-outs (hair, chair backs); without it the pack falls back to the MediaPipe segmenter.
