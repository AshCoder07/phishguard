"""
PhishGuard - DistilBERT Model Definition and Training
"""

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from torch.optim import AdamW
from transformers import (
    DistilBertTokenizer, 
    DistilBertModel, 
    DistilBertConfig,
    get_linear_schedule_with_warmup
)
import pandas as pd
import numpy as np
from pathlib import Path
from tqdm import tqdm
import time
import yaml


class PhishingURLDataset(Dataset):
    """Dataset class for phishing URL detection."""
    
    def __init__(self, urls, labels, tokenizer, max_length=512):
        """
        Initialize dataset.
        
        Args:
            urls: List of URL strings
            labels: List of labels (0=legitimate, 1=phishing)
            tokenizer: DistilBERT tokenizer
            max_length: Maximum sequence length
        """
        self.urls = urls
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length
    
    def __len__(self):
        return len(self.urls)
    
    def __getitem__(self, idx):
        url = str(self.urls[idx])
        label = self.labels[idx]
        
        # Tokenize URL
        encoding = self.tokenizer.encode_plus(
            url,
            add_special_tokens=True,
            max_length=self.max_length,
            padding='max_length',
            truncation=True,
            return_attention_mask=True,
            return_tensors='pt'
        )
        
        return {
            'input_ids': encoding['input_ids'].flatten(),
            'attention_mask': encoding['attention_mask'].flatten(),
            'label': torch.tensor(label, dtype=torch.long)
        }


class PhishGuardDistilBERT(nn.Module):
    """DistilBERT model for phishing detection."""
    
    def __init__(self, num_labels=2, dropout=0.2):
        """
        Initialize model.
        
        Args:
            num_labels: Number of output classes (2 for binary)
            dropout: Dropout probability
        """
        super(PhishGuardDistilBERT, self).__init__()
        
        # Load pretrained DistilBERT
        self.distilbert = DistilBertModel.from_pretrained('distilbert-base-uncased')
        
        # Classification head
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Sequential(
            nn.Linear(768, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, num_labels)
        )
    
    def forward(self, input_ids, attention_mask):
        """
        Forward pass.
        
        Args:
            input_ids: Token IDs
            attention_mask: Attention mask
            
        Returns:
            Logits for each class
        """
        # Get DistilBERT outputs
        outputs = self.distilbert(
            input_ids=input_ids,
            attention_mask=attention_mask
        )
        
        # Use [CLS] token representation
        pooled_output = outputs.last_hidden_state[:, 0]
        
        # Apply dropout and classifier
        pooled_output = self.dropout(pooled_output)
        logits = self.classifier(pooled_output)
        
        return logits


class PhishGuardTrainer:
    """Trainer class for PhishGuard model."""
    
    def __init__(self, model, train_loader, val_loader, device, config):
        """
        Initialize trainer.
        
        Args:
            model: PhishGuard model
            train_loader: Training data loader
            val_loader: Validation data loader
            device: Device to train on (cuda/cpu)
            config: Training configuration
        """
        self.model = model.to(device)
        self.train_loader = train_loader
        self.val_loader = val_loader
        self.device = device
        self.config = config
        
        # Enable gradient accumulation for smaller GPUs (configurable or auto)
        self.gradient_accumulation_steps = config.get('gradient_accumulation_steps', 4)
        
        # Enable automatic mixed precision for GPU
        self.use_amp = config.get('use_amp', device.type == 'cuda')
        if self.use_amp:
            self.scaler = torch.cuda.amp.GradScaler()
        
        # Optimizer
        self.optimizer = AdamW(
            model.parameters(),
            lr=config['learning_rate'],
            weight_decay=config['weight_decay']
        )
        
        # Learning rate scheduler
        total_steps = len(train_loader) * config['num_epochs']
        self.scheduler = get_linear_schedule_with_warmup(
            self.optimizer,
            num_warmup_steps=config['warmup_steps'],
            num_training_steps=total_steps
        )
        
        # Loss function
        self.criterion = nn.CrossEntropyLoss()
        
        # Initialize gradients
        self.optimizer.zero_grad()
        
        # Metrics tracking
        self.train_losses = []
        self.val_losses = []
        self.val_accuracies = []
        
    def train_epoch(self):
        """Train for one epoch."""
        self.model.train()
        total_loss = 0
        correct = 0
        total = 0
        
        progress_bar = tqdm(self.train_loader, desc='Training')
        
        for i, batch in enumerate(progress_bar):
            # Move batch to device
            input_ids = batch['input_ids'].to(self.device)
            attention_mask = batch['attention_mask'].to(self.device)
            labels = batch['label'].to(self.device)
            
            # Forward pass with mixed precision
            if self.use_amp:
                with torch.cuda.amp.autocast():
                    logits = self.model(input_ids, attention_mask)
                    loss = self.criterion(logits, labels)
                    loss = loss / self.gradient_accumulation_steps
            else:
                logits = self.model(input_ids, attention_mask)
                loss = self.criterion(logits, labels)
                loss = loss / self.gradient_accumulation_steps
            
            # Backward pass
            if self.use_amp:
                self.scaler.scale(loss).backward()
            else:
                loss.backward()
            
            # Update weights with gradient accumulation
            if (i + 1) % self.gradient_accumulation_steps == 0:
                if self.use_amp:
                    self.scaler.unscale_(self.optimizer)
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    self.scaler.step(self.optimizer)
                    self.scaler.update()
                else:
                    torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    self.optimizer.step()
                
                self.scheduler.step()
                self.optimizer.zero_grad()
            
            # Track metrics
            total_loss += loss.item() * self.gradient_accumulation_steps
            predictions = torch.argmax(logits, dim=1)
            correct += (predictions == labels).sum().item()
            total += labels.size(0)
            
            # Update progress bar
            progress_bar.set_postfix({
                'loss': loss.item() * self.gradient_accumulation_steps,
                'acc': correct / total
            })
        
        avg_loss = total_loss / len(self.train_loader)
        accuracy = correct / total
        
        return avg_loss, accuracy
    
    def validate(self):
        """Validate model."""
        self.model.eval()
        total_loss = 0
        correct = 0
        total = 0
        all_predictions = []
        all_labels = []
        
        with torch.no_grad():
            for batch in tqdm(self.val_loader, desc='Validation'):
                # Move batch to device
                input_ids = batch['input_ids'].to(self.device)
                attention_mask = batch['attention_mask'].to(self.device)
                labels = batch['label'].to(self.device)
                
                # Forward pass
                logits = self.model(input_ids, attention_mask)
                loss = self.criterion(logits, labels)
                
                # Track metrics
                total_loss += loss.item()
                predictions = torch.argmax(logits, dim=1)
                correct += (predictions == labels).sum().item()
                total += labels.size(0)
                
                all_predictions.extend(predictions.cpu().numpy())
                all_labels.extend(labels.cpu().numpy())
        
        avg_loss = total_loss / len(self.val_loader)
        accuracy = correct / total
        
        return avg_loss, accuracy, all_predictions, all_labels
    
    def train(self, num_epochs, save_dir='models'):
        """
        Train model for multiple epochs.
        
        Args:
            num_epochs: Number of epochs to train
            save_dir: Directory to save checkpoints
        """
        save_dir = Path(save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        
        best_val_acc = 0.0
        
        print("=" * 70)
        print("🚀 Starting DistilBERT Training")
        print("=" * 70)
        print(f"Device: {self.device}")
        if self.device.type == 'cuda':
            print(f"GPU: {torch.cuda.get_device_name(0)}")
            print(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB")
            print(f"Mixed Precision: {'Enabled' if self.use_amp else 'Disabled'}")
            print(f"Batch Size: {self.train_loader.batch_size}")
            print(f"Gradient Accumulation: {self.gradient_accumulation_steps} steps")
            effective_batch = self.train_loader.batch_size * self.gradient_accumulation_steps
            print(f"Effective Batch Size: {effective_batch}")
        print(f"Training batches: {len(self.train_loader)}")
        print(f"Validation batches: {len(self.val_loader)}")
        print(f"Epochs: {num_epochs}")
        print("=" * 70)
        
        for epoch in range(num_epochs):
            print(f"\n📍 Epoch {epoch + 1}/{num_epochs}")
            
            # Train
            train_loss, train_acc = self.train_epoch()
            
            # Validate
            val_loss, val_acc, predictions, labels = self.validate()
            
            # Track metrics
            self.train_losses.append(train_loss)
            self.val_losses.append(val_loss)
            self.val_accuracies.append(val_acc)
            
            # Print metrics
            print(f"\n📊 Epoch {epoch + 1} Results:")
            print(f"   Train Loss: {train_loss:.4f} | Train Acc: {train_acc:.4f}")
            print(f"   Val Loss:   {val_loss:.4f} | Val Acc:   {val_acc:.4f}")
            
            # GPU memory cleanup
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
                mem_allocated = torch.cuda.memory_allocated(0) / 1024**3
                mem_reserved = torch.cuda.memory_reserved(0) / 1024**3
                print(f"   GPU Memory: {mem_allocated:.2f}GB allocated, {mem_reserved:.2f}GB reserved")
            
            # Save best model
            if val_acc > best_val_acc:
                best_val_acc = val_acc
                checkpoint_path = save_dir / 'phishguard_distilbert_best.pt'
                torch.save({
                    'epoch': epoch,
                    'model_state_dict': self.model.state_dict(),
                    'optimizer_state_dict': self.optimizer.state_dict(),
                    'val_acc': val_acc,
                    'val_loss': val_loss,
                }, checkpoint_path)
                print(f"   ✅ New best model saved! (Val Acc: {val_acc:.4f})")
        
        print("\n" + "=" * 70)
        print(f"✅ Training Complete!")
        print(f"🏆 Best Validation Accuracy: {best_val_acc:.4f} ({best_val_acc*100:.2f}%)")
        print("=" * 70)
        
        return best_val_acc


def load_config(config_path='config.yaml'):
    """Load configuration from YAML file."""
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    return config


def main():
    """Main training function."""
    import sys
    
    # Check for quick mode
    quick_mode = '--quick' in sys.argv or '-q' in sys.argv
    
    print("🛡️  PhishGuard - DistilBERT Training")
    if quick_mode:
        print("⚡ QUICK MODE: Training on 20% subset")
    print("=" * 70)
    
    # Load config
    config = load_config()
    train_config = config['TRAINING']
    model_config = config['MODEL']
    
    # Set device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"💻 Device: {device}")
    
    # Load data
    print("\n📥 Loading data...")
    if quick_mode:
        train_df = pd.read_csv('data/processed/train_quick.csv')
        val_df = pd.read_csv('data/processed/val_quick.csv')
    else:
        train_df = pd.read_csv('data/processed/train.csv')
        val_df = pd.read_csv('data/processed/val.csv')
    
    print(f"   Train: {len(train_df)} URLs")
    print(f"   Validation: {len(val_df)} URLs")
    
    # Initialize tokenizer
    print("\n🔧 Initializing tokenizer...")
    tokenizer = DistilBertTokenizer.from_pretrained('distilbert-base-uncased')
    
    # Create datasets
    print("📦 Creating datasets...")
    max_length = model_config['MAX_LENGTH']
    train_dataset = PhishingURLDataset(
        train_df['url'].tolist(),
        train_df['label'].tolist(),
        tokenizer,
        max_length=max_length
    )
    
    val_dataset = PhishingURLDataset(
        val_df['url'].tolist(),
        val_df['label'].tolist(),
        tokenizer,
        max_length=max_length
    )
    
    # Create dataloaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=train_config['BATCH_SIZE'],
        shuffle=True,
        num_workers=0
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=train_config['BATCH_SIZE'] * 2,
        shuffle=False,
        num_workers=0
    )
    
    # Initialize model
    print("\n🤖 Initializing DistilBERT model...")
    model = PhishGuardDistilBERT(num_labels=2, dropout=0.2)
    
    # Count parameters
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"   Total parameters: {total_params:,}")
    print(f"   Trainable parameters: {trainable_params:,}")
    
    # Initialize trainer
    training_config = {
        'learning_rate': train_config['LEARNING_RATE'],
        'weight_decay': train_config['WEIGHT_DECAY'],
        'num_epochs': train_config['NUM_EPOCHS'],
        'warmup_steps': train_config['WARMUP_STEPS'],
        'gradient_accumulation_steps': train_config.get('GRADIENT_ACCUMULATION_STEPS', 4),
        'use_amp': train_config.get('FP16', True) and device.type == 'cuda'
    }
    
    trainer = PhishGuardTrainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        device=device,
        config=training_config
    )
    
    # Train
    best_acc = trainer.train(num_epochs=train_config['NUM_EPOCHS'])
    
    print(f"\n🎯 Final Results:")
    print(f"   Best Validation Accuracy: {best_acc:.4f} ({best_acc*100:.2f}%)")
    print(f"   Baseline (Gradient Boosting): 98.35%")
    
    if best_acc > 0.9835:
        print(f"   ✅ DistilBERT outperforms baseline by {(best_acc-0.9835)*100:.2f}%!")
    else:
        print(f"   ⚠️  DistilBERT underperforms baseline. Consider:")
        print(f"      - More epochs")
        print(f"      - Different learning rate")
        print(f"      - Data augmentation")


if __name__ == "__main__":
    main()
