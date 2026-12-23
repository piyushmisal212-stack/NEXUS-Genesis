from visuals.beam_bending import generate_beam_bending_diagram

def main():
    output = generate_beam_bending_diagram(
        load_kN=10,
        length_m=2.0
    )

    print(f"[OK] Diagram generated successfully")
    print(f"[PATH] {output}")

if __name__ == "__main__":
    main()