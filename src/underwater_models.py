"""Stage 7.2 learned perception network.

One architecture is used for both learned baselines so that they differ in a
single thing: memory. `temporal=False` resets the memory before every frame,
so the network only ever sees the current frame. `temporal=True` carries the
memory forward, so frame t is predicted from frames 0..t (never later frames).
Both versions have exactly the same parameters.
"""
import torch
from torch import nn
import torch.nn.functional as F


def conv_block(in_channels, out_channels, stride=1):
    return nn.Sequential(nn.Conv2d(in_channels, out_channels, 3, stride, 1),
                         nn.GroupNorm(8, out_channels), nn.SiLU())


class ConvGRUCell(nn.Module):
    """A convolutional GRU: a memory map that is updated with each new frame."""

    def __init__(self, channels):
        super().__init__()
        self.gates = nn.Conv2d(2 * channels, 2 * channels, 3, padding=1)
        self.candidate = nn.Conv2d(2 * channels, channels, 3, padding=1)

    def forward(self, x, memory):
        update, reset = torch.sigmoid(self.gates(torch.cat([x, memory], 1))).chunk(2, 1)
        candidate = torch.tanh(self.candidate(torch.cat([x, reset * memory], 1)))
        return (1 - update) * memory + update * candidate


class PerceptionNet(nn.Module):
    """Encoder (64->8 px) -> ConvGRU memory at 8x8 -> decoder with skip connections.

    Input: frames [B,T,H,W,3] in [0,1] (invalid pixels are 0) and validity
    masks [B,T,H,W]. Output: logits [B,T,outputs,H,W].
    """

    def __init__(self, temporal=True, width=32, outputs=1):
        super().__init__()
        self.temporal = temporal
        self.enc1 = conv_block(4, width)                    # 64 x 64
        self.enc2 = conv_block(width, 2 * width, stride=2)  # 32 x 32
        self.enc3 = conv_block(2 * width, 2 * width, stride=2)  # 16 x 16
        self.enc4 = conv_block(2 * width, 2 * width, stride=2)  # 8 x 8
        self.memory = ConvGRUCell(2 * width)
        self.dec3 = conv_block(4 * width, 2 * width)
        self.dec2 = conv_block(4 * width, width)
        self.dec1 = conv_block(2 * width, width)
        self.head = nn.Conv2d(width, outputs, 1)

    def forward(self, frames, masks):
        batch, steps = frames.shape[:2]
        x = torch.cat([frames, masks.unsqueeze(-1).to(frames.dtype)], -1)
        x = x.flatten(0, 1).permute(0, 3, 1, 2)  # every frame encoded independently
        e1 = self.enc1(x)
        e2 = self.enc2(e1)
        e3 = self.enc3(e2)
        codes = self.enc4(e3).unflatten(0, (batch, steps))
        memory = torch.zeros_like(codes[:, 0])
        states = []
        for t in range(steps):  # the only step that runs in time order
            if not self.temporal:
                memory = torch.zeros_like(memory)
            memory = self.memory(codes[:, t], memory)
            states.append(memory)
        h = torch.stack(states, 1).flatten(0, 1)
        d = self.dec3(torch.cat([F.interpolate(h, scale_factor=2), e3], 1))
        d = self.dec2(torch.cat([F.interpolate(d, scale_factor=2), e2], 1))
        d = self.dec1(torch.cat([F.interpolate(d, scale_factor=2), e1], 1))
        return self.head(d).unflatten(0, (batch, steps))


def parameter_count(model):
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
