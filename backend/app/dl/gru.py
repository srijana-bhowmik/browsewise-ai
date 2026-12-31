"""Small GRU that predicts the next category from the whole session so far."""
import copy

import torch
from torch import nn


class NextCategory(nn.Module):
    def __init__(self, classes: int, embedding: int = 8, hidden: int = 24):
        super().__init__()
        self.embed = nn.Embedding(classes + 1, embedding, padding_idx=classes)
        self.gru = nn.GRU(embedding, hidden, batch_first=True)
        self.head = nn.Linear(hidden, classes)

    def forward(self, x):
        return self.head(self.gru(self.embed(x))[0])


def _batch(sequences, pad):
    inputs = nn.utils.rnn.pad_sequence([torch.tensor(s[:-1]) for s in sequences], True, pad)
    targets = nn.utils.rnn.pad_sequence([torch.tensor(s[1:]) for s in sequences], True, -100)
    return inputs, targets


def train_and_score(train, valid, test, classes: int, epochs: int = 40, seed: int = 42) -> float:
    torch.manual_seed(seed)
    model = NextCategory(classes)
    optimiser = torch.optim.Adam(model.parameters(), lr=0.01)
    loss_fn = nn.CrossEntropyLoss(ignore_index=-100)
    (x, y), (vx, vy) = _batch(train, classes), _batch(valid, classes)
    best, best_state, patience = float("inf"), None, 0
    for _ in range(epochs):
        model.train()
        for chunk in torch.randperm(len(x)).split(32):
            optimiser.zero_grad()
            loss_fn(model(x[chunk]).flatten(0, 1), y[chunk].flatten()).backward()
            optimiser.step()
        model.eval()
        with torch.no_grad():
            loss = loss_fn(model(vx).flatten(0, 1), vy.flatten()).item()
        if loss < best:
            best, best_state, patience = loss, copy.deepcopy(model.state_dict()), 0
        else:
            patience += 1
            if patience >= 5:  # early stopping
                break
    model.load_state_dict(best_state)
    model.eval()
    tx, ty = _batch(test, classes)
    with torch.no_grad():
        predicted = model(tx).argmax(-1)
    mask = ty != -100
    return float((predicted[mask] == ty[mask]).float().mean())
