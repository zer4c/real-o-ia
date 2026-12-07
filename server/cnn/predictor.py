"""Inference architecture and preprocessing from CNN_fix_v4.ipynb."""
import base64
from io import BytesIO

import torch
from PIL import Image, ImageOps
from torch import nn
from torchvision import transforms


def convolutional_block(input_channels, output_channels):
    return nn.Sequential(
        nn.Conv2d(input_channels, output_channels, 3, padding=1, bias=False),
        nn.BatchNorm2d(output_channels),
        nn.ReLU(inplace=True),
        nn.Conv2d(output_channels, output_channels, 3, padding=1, bias=False),
        nn.BatchNorm2d(output_channels),
        nn.ReLU(inplace=True),
        nn.MaxPool2d(2),
    )


class ConvolutionalNeuralNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(*(convolutional_block(a, b) for a, b in zip(
            (3, 32, 64, 128), (32, 64, 128, 256)
        )))
        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0), nn.Linear(256, 2)
        )

    def forward(self, image):
        return self.classifier(self.features(image))


class CNNDetector:
    def __init__(self, directory):
        self.model = ConvolutionalNeuralNet()
        checkpoint = torch.load(
            directory / "best_model_real_vs_ai_v4.5.pth", map_location="cpu", weights_only=True
        )
        self.model.load_state_dict(checkpoint)
        self.model.eval()
        self.resize = transforms.Compose([transforms.Resize(294), transforms.CenterCrop(256)])
        self.tensor = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ])

    @torch.inference_mode()
    def predecir(self, path):
        with Image.open(path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
        width, height = image.size
        if min(width, height) > 256:
            scale = 256 / min(width, height)
            image = image.resize((round(width * scale), round(height * scale)), Image.Resampling.LANCZOS)
        with BytesIO() as buffer:
            image.save(buffer, format="JPEG", quality=85)
            buffer.seek(0)
            image = self.resize(Image.open(buffer).convert("RGB"))

        probabilities = self.model(self.tensor(image).unsqueeze(0)).softmax(dim=1)[0]
        # ImageFolder sorts class names alphabetically: FAKE, REAL.
        index = int(probabilities.argmax())
        label = "INCIERTO" if float(probabilities[index]) < 0.65 else ("FAKE", "REAL")[index]
        with BytesIO() as buffer:
            image.save(buffer, format="PNG")
            preview = base64.b64encode(buffer.getvalue()).decode("ascii")
        return {"prediccion": label, "puntuacion_ia": float(probabilities[0]), "preview": preview}
