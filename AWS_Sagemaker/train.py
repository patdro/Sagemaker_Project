import argparse
import os
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models

def parse_args():
    """
    Parses command-line arguments.
    SageMaker injects certain environment variables (like SM_MODEL_DIR and SM_CHANNEL_TRAIN)
    that help locate the model output directory and training data.
    """
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch-size', type=int, default=32, help='Batch size for training')
    parser.add_argument('--epochs', type=int, default=10, help='Number of training epochs')
    parser.add_argument('--learning-rate', type=float, default=0.001, help='Learning rate for optimizer')
    # SM_MODEL_DIR and SM_CHANNEL_TRAIN are set by SageMaker during training.
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR'))
    parser.add_argument('--training-data', type=str, default=os.environ.get('SM_CHANNEL_TRAIN'))
    return parser.parse_args()

def load_data(training_data_dir):
    """
    Loads and preprocesses the data.
    In this example, we're using the MNIST dataset directly from Keras.
    If you have a custom dataset, you might read from CSV files stored in 'training_data_dir'.
    """
    (x_train, y_train), (x_test, y_test) = tf.keras.datasets.mnist.load_data()
    # Normalize the pixel values and add a channel dimension
    x_train = x_train.astype("float32") / 255.0
    x_test = x_test.astype("float32") / 255.0
    x_train = np.expand_dims(x_train, -1)
    x_test = np.expand_dims(x_test, -1)
    return (x_train, y_train), (x_test, y_test)

def build_model(input_shape, num_classes, learning_rate):
    """
    Builds a simple CNN model.
    The model uses two convolutional layers, pooling, and dense layers at the end.
    """
    model = models.Sequential([
        layers.Conv2D(32, kernel_size=(3, 3), activation='relu', input_shape=input_shape),
        layers.MaxPooling2D(pool_size=(2, 2)),
        layers.Conv2D(64, (3, 3), activation='relu'),
        layers.MaxPooling2D(pool_size=(2, 2)),
        layers.Flatten(),
        layers.Dense(128, activation='relu'),
        layers.Dense(num_classes, activation='softmax')
    ])
    model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=learning_rate),
                  loss='sparse_categorical_crossentropy',
                  metrics=['accuracy'])
    return model

def main():
    # Parse hyperparameters and environment variables
    args = parse_args()
    
    # Load and preprocess data
    (x_train, y_train), (x_test, y_test) = load_data(args.training_data)
    
    # Build the model
    input_shape = x_train.shape[1:]
    num_classes = 10  # For MNIST, there are 10 classes (digits 0-9)
    model = build_model(input_shape, num_classes, args.learning_rate)
    
    # Define callbacks for checkpointing and early stopping
    checkpoint_cb = tf.keras.callbacks.ModelCheckpoint(
        filepath=os.path.join(args.model_dir, 'model.{epoch:02d}-{val_loss:.2f}.h5'),
        monitor='val_loss',
        save_best_only=True,
        verbose=1
    )
    earlystop_cb = tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=3, verbose=1)
    
    # Optionally, add a TensorBoard callback to monitor training (logs can be viewed via TensorBoard)
    tensorboard_cb = tf.keras.callbacks.TensorBoard(log_dir=os.path.join(args.model_dir, 'logs'))
    
    # Train the model
    model.fit(
        x_train, y_train,
        validation_data=(x_test, y_test),
        batch_size=args.batch_size,
        epochs=args.epochs,
        callbacks=[checkpoint_cb, earlystop_cb, tensorboard_cb],
        verbose=1
    )
    
    # Save the final model for deployment
    model.save(os.path.join(args.model_dir, 'final_model.h5'))
    
if __name__ == "__main__":
    main()
