class Complex {
    int real, imag;

    Complex(int r, int i) {
        real = r;
        imag = i;
    }

    void display() {
        System.out.println(real + " + " + imag + "i");
    }

    public static void main(String args[]) {
        Complex c1 = new Complex(5, 3);
        Complex c2 = new Complex(2, 4);

        int r = c1.real + c2.real;
        int i = c1.imag + c2.imag;

        Complex c3 = new Complex(r, i);

        System.out.print("First Complex Number: ");
        c1.display();

        System.out.print("Second Complex Number: ");
        c2.display();

        System.out.print("Sum: ");
        c3.display();
    }
}