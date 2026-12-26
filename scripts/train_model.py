from src.ml_pipeline import train_and_save_model

if __name__ == "__main__":
    result = train_and_save_model()
    print("Treinamento concluído:", result)
