# -*- coding: utf-8 -*-
"""
简化 Informer（Zhou et al., AAAI 2021）编码器—解码器结构。
序列长度 168 时采用标准多头注意力以保证稳定；保留蒸馏卷积与解码器交叉注意力框架。
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class PositionalEmbedding(nn.Module):
    def __init__(self, d_model: int, max_len: int = 512):
        super().__init__()
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div)
        pe[:, 1::2] = torch.cos(position * div)
        self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.pe[:, : x.size(1), :]


class TokenEmbedding(nn.Module):
    def __init__(self, c_in: int, d_model: int):
        super().__init__()
        self.proj = nn.Linear(c_in, d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.proj(x)


class DataEmbedding(nn.Module):
    def __init__(self, c_in: int, d_model: int, dropout: float):
        super().__init__()
        self.value = TokenEmbedding(c_in, d_model)
        self.position = PositionalEmbedding(d_model)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.position(self.value(x)))


class FullAttention(nn.Module):
    def __init__(self, mask_flag: bool, factor: int, scale: float | None, attention_dropout: float, n_heads: int):
        super().__init__()
        self.mask_flag = mask_flag
        self.scale = scale
        self.dropout = nn.Dropout(attention_dropout)
        self.n_heads = n_heads

    def forward(self, q, k, v, attn_mask=None):
        B, L, H, E = q.shape
        _, S, _, D = v.shape
        scale = self.scale or 1.0 / math.sqrt(E)
        scores = torch.einsum("blhe,bshe->bhls", q, k) * scale
        if self.mask_flag:
            mask = torch.triu(torch.ones(L, S, device=q.device, dtype=torch.bool), diagonal=1)
            scores.masked_fill_(mask.unsqueeze(0).unsqueeze(0), float("-inf"))
        A = self.dropout(torch.softmax(scores, dim=-1))
        out = torch.einsum("bhls,bshd->blhd", A, v)
        return out.contiguous(), A


class AttentionLayer(nn.Module):
    def __init__(self, attention, d_model, n_heads, d_keys=None, d_values=None):
        super().__init__()
        d_keys = d_keys or (d_model // n_heads)
        d_values = d_values or (d_model // n_heads)
        self.inner = attention
        self.query = nn.Linear(d_model, d_keys * n_heads)
        self.key = nn.Linear(d_model, d_keys * n_heads)
        self.value = nn.Linear(d_model, d_values * n_heads)
        self.out = nn.Linear(d_values * n_heads, d_model)
        self.n_heads = n_heads

    def forward(self, q, k, v, attn_mask=None):
        B, L, _ = q.shape
        _, S, _ = k.shape
        H = self.n_heads
        q = self.query(q).view(B, L, H, -1)
        k = self.key(k).view(B, S, H, -1)
        v = self.value(v).view(B, S, H, -1)
        out, _ = self.inner(q, k, v, attn_mask)
        out = out.view(B, L, -1)
        return self.out(out)


class EncoderLayer(nn.Module):
    def __init__(self, attention, d_model, d_ff, dropout, activation=nn.GELU):
        super().__init__()
        self.attn = attention
        self.conv1 = nn.Conv1d(d_model, d_ff, kernel_size=1)
        self.conv2 = nn.Conv1d(d_ff, d_model, kernel_size=1)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)
        self.activation = activation()

    def forward(self, x, attn_mask=None):
        x = x + self.dropout(self.attn(x, x, x, attn_mask))
        y = x.transpose(1, 2)
        y = self.dropout(self.activation(self.conv1(y)))
        y = self.dropout(self.conv2(y)).transpose(1, 2)
        return self.norm2(self.norm1(x) + y)


class Encoder(nn.Module):
    def __init__(self, attn_layers, conv_layers=None, norm_layer=None):
        super().__init__()
        self.attn_layers = nn.ModuleList(attn_layers)
        self.conv_layers = nn.ModuleList(conv_layers) if conv_layers else None
        self.norm = norm_layer

    def forward(self, x, attn_mask=None):
        for i, layer in enumerate(self.attn_layers):
            x = layer(x, attn_mask)
            if self.conv_layers is not None and i < len(self.conv_layers):
                x = self.conv_layers[i](x.transpose(1, 2)).transpose(1, 2)
        return self.norm(x) if self.norm else x


class DecoderLayer(nn.Module):
    def __init__(self, self_attention, cross_attention, d_model, d_ff, dropout, activation=nn.GELU):
        super().__init__()
        self.self_attn = self_attention
        self.cross_attn = cross_attention
        self.conv1 = nn.Conv1d(d_model, d_ff, kernel_size=1)
        self.conv2 = nn.Conv1d(d_ff, d_model, kernel_size=1)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.norm3 = nn.LayerNorm(d_model)
        self.dropout = nn.Dropout(dropout)
        self.activation = activation()

    def forward(self, x, cross, x_mask=None, cross_mask=None):
        x = x + self.dropout(self.self_attn(x, x, x, x_mask))
        x = x + self.dropout(self.cross_attn(x, cross, cross, cross_mask))
        y = x.transpose(1, 2)
        y = self.dropout(self.activation(self.conv1(y)))
        y = self.dropout(self.conv2(y)).transpose(1, 2)
        return self.norm3(self.norm2(self.norm1(x) + y))


class Decoder(nn.Module):
    def __init__(self, layers, norm_layer=None, projection=None):
        super().__init__()
        self.layers = nn.ModuleList(layers)
        self.norm = norm_layer
        self.projection = projection

    def forward(self, x, cross, x_mask=None, cross_mask=None):
        for layer in self.layers:
            x = layer(x, cross, x_mask, cross_mask)
        if self.norm:
            x = self.norm(x)
        if self.projection is not None:
            x = self.projection(x)
        return x


class InformerForecaster(nn.Module):
    def __init__(
        self,
        enc_in: int,
        dec_in: int,
        c_out: int,
        seq_len: int,
        label_len: int,
        out_len: int,
        factor: int = 5,
        d_model: int = 64,
        n_heads: int = 4,
        e_layers: int = 2,
        d_layers: int = 1,
        d_ff: int = 256,
        dropout: float = 0.1,
    ):
        super().__init__()
        self.pred_len = out_len
        self.label_len = label_len

        self.enc_embedding = DataEmbedding(enc_in, d_model, dropout)
        self.dec_embedding = DataEmbedding(dec_in, d_model, dropout)

        def make_attn(mask_flag: bool):
            return AttentionLayer(
                FullAttention(mask_flag, factor, None, dropout, n_heads),
                d_model,
                n_heads,
            )

        enc_layers = [EncoderLayer(make_attn(False), d_model, d_ff, dropout) for _ in range(e_layers)]
        conv_layers = [nn.Conv1d(d_model, d_model, kernel_size=3, padding=1, padding_mode="circular") for _ in range(e_layers - 1)]
        self.encoder = Encoder(enc_layers, conv_layers, nn.LayerNorm(d_model))

        dec_layers = [
            DecoderLayer(make_attn(True), make_attn(False), d_model, d_ff, dropout) for _ in range(d_layers)
        ]
        self.decoder = Decoder(dec_layers, nn.LayerNorm(d_model))
        self.projection = nn.Linear(d_model, c_out)

    def forward(self, x_enc: torch.Tensor, x_dec: torch.Tensor) -> torch.Tensor:
        enc_out = self.encoder(self.enc_embedding(x_enc))
        dec_out = self.decoder(self.dec_embedding(x_dec), enc_out)
        return self.projection(dec_out[:, -self.pred_len :, :]).squeeze(-1)
